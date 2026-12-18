import csv
import io
from collections import defaultdict
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import is_customer_user
from app.models.inventory import InventoryItem
from app.models.production import ProductionRecord
from app.models.project import Project
from app.models.quality import Defect, Inspection, NCRRecord
from app.models.service import RMARequest, WarrantyClaim
from app.models.shipment import Shipment
from app.models.supplier import Supplier
from app.models.user import User
from app.utils.calculations import calculate_production_metrics

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Reporting"])


def _apply_project_filters(
    query,
    project_model,
    current_user: User,
    customer_id: Optional[int],
    facility_id: Optional[int],
    status_filter: Optional[str],
):
    if is_customer_user(current_user):
        query = query.filter(project_model.customer_id == current_user.customer_id)
    elif customer_id is not None:
        query = query.filter(project_model.customer_id == customer_id)
    if facility_id is not None:
        query = query.filter(project_model.facility_id == facility_id)
    if status_filter:
        query = query.filter(project_model.status == status_filter)
    return query


@router.get("/executive")
def executive_dashboard(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    project_id: Optional[int] = None,
    facility_id: Optional[int] = None,
    customer_id: Optional[int] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj_q = _apply_project_filters(db.query(Project), Project, current_user, customer_id, facility_id, status_filter)
    if project_id is not None:
        proj_q = proj_q.filter(Project.id == project_id)
    projects = proj_q.all()
    project_ids = [p.id for p in projects]

    total_projects = len(projects)
    active_projects = sum(1 for p in projects if p.status in ("On Track", "At Risk", "Delayed"))
    delayed_projects = sum(1 for p in projects if p.status == "Delayed")
    completed_projects = sum(1 for p in projects if p.status == "Completed")

    prod_q = db.query(ProductionRecord)
    if project_ids or is_customer_user(current_user) or project_id is not None or customer_id is not None or facility_id is not None:
        prod_q = prod_q.filter(ProductionRecord.project_id.in_(project_ids or [-1]))
    if start_date:
        prod_q = prod_q.filter(ProductionRecord.production_date >= start_date)
    if end_date:
        prod_q = prod_q.filter(ProductionRecord.production_date <= end_date)
    prod_records = prod_q.all()

    total_planned = sum(r.planned_quantity for r in prod_records)
    total_actual = sum(r.actual_quantity for r in prod_records)
    total_good = sum(r.good_units for r in prod_records)
    total_defective = sum(r.defective_quantity for r in prod_records)
    prod_metrics = calculate_production_metrics(total_planned, total_actual, total_good, total_defective)

    # Inventory availability
    inv_q = db.query(InventoryItem)
    if facility_id is not None:
        inv_q = inv_q.filter(InventoryItem.facility_id == facility_id)
    inv_items = inv_q.all()
    if is_customer_user(current_user):
        inventory_availability_pct = 100.0
    elif inv_items:
        healthy = sum(1 for i in inv_items if not i.low_stock_alert)
        inventory_availability_pct = round((healthy / len(inv_items)) * 100.0, 2)
    else:
        inventory_availability_pct = 0.0

    # Shipments on-time delivery
    ship_q = db.query(Shipment)
    if project_ids or is_customer_user(current_user) or project_id is not None or customer_id is not None or facility_id is not None:
        ship_q = ship_q.filter(Shipment.project_id.in_(project_ids or [-1]))
    shipments = ship_q.all()
    delivered = [s for s in shipments if s.status == "Delivered"]
    if delivered:
        on_time = sum(
            1
            for s in delivered
            if s.actual_delivery_date and s.expected_delivery_date and s.actual_delivery_date <= s.expected_delivery_date
        )
        on_time_delivery_pct = round((on_time / len(delivered)) * 100.0, 2)
    else:
        on_time_delivery_pct = 100.0 if shipments else 0.0

    # Open service requests (RMA + Warranty)
    rma_q = db.query(RMARequest).filter(RMARequest.status.notin_(["Completed", "Rejected"]))
    war_q = db.query(WarrantyClaim).filter(WarrantyClaim.status.notin_(["Resolved", "Rejected"]))
    if is_customer_user(current_user):
        rma_q = rma_q.filter(RMARequest.customer_id == current_user.customer_id)
        war_q = war_q.filter(WarrantyClaim.customer_id == current_user.customer_id)
    elif customer_id is not None:
        rma_q = rma_q.filter(RMARequest.customer_id == customer_id)
        war_q = war_q.filter(WarrantyClaim.customer_id == customer_id)
    open_service_requests = rma_q.count() + war_q.count()

    return {
        "total_projects": total_projects,
        "active_projects": active_projects,
        "delayed_projects": delayed_projects,
        "completed_projects": completed_projects,
        "total_production": total_actual,
        "average_production_yield_pct": prod_metrics["yield_pct"],
        "overall_defect_rate_pct": prod_metrics["defect_rate_pct"],
        "inventory_availability_pct": inventory_availability_pct,
        "on_time_delivery_pct": on_time_delivery_pct,
        "open_service_requests": open_service_requests,
    }


@router.get("/projects")
def project_analytics(
    customer_id: Optional[int] = None,
    facility_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = _apply_project_filters(db.query(Project), Project, current_user, customer_id, facility_id, None)
    projects = query.all()
    status_counts = defaultdict(int)
    stage_counts = defaultdict(int)
    for p in projects:
        status_counts[p.status] += 1
        stage_counts[p.stage] += 1
    return {
        "status_distribution": [{"name": k, "value": v} for k, v in status_counts.items()],
        "stage_distribution": [{"name": k, "value": v} for k, v in stage_counts.items()],
        "progress_by_project": [
            {"name": p.project_code, "title": p.name, "progress": p.progress_percentage, "status": p.status}
            for p in projects[:15]
        ],
    }


@router.get("/production")
def production_analytics(
    project_id: Optional[int] = None,
    facility_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(ProductionRecord).join(Project, ProductionRecord.project_id == Project.id)
    if is_customer_user(current_user):
        query = query.filter(Project.customer_id == current_user.customer_id)
    if project_id is not None:
        query = query.filter(ProductionRecord.project_id == project_id)
    if facility_id is not None:
        query = query.filter(ProductionRecord.facility_id == facility_id)
    if start_date:
        query = query.filter(ProductionRecord.production_date >= start_date)
    if end_date:
        query = query.filter(ProductionRecord.production_date <= end_date)
    records = query.order_by(ProductionRecord.production_date.asc()).all()

    monthly = defaultdict(lambda: {"planned": 0, "actual": 0, "good": 0, "defective": 0})
    for r in records:
        key = r.production_date.strftime("%Y-%m")
        monthly[key]["planned"] += r.planned_quantity
        monthly[key]["actual"] += r.actual_quantity
        monthly[key]["good"] += r.good_units
        monthly[key]["defective"] += r.defective_quantity

    monthly_series = []
    for month, vals in sorted(monthly.items()):
        m = calculate_production_metrics(vals["planned"], vals["actual"], vals["good"], vals["defective"])
        monthly_series.append({"month": month, **vals, **m})

    return {"monthly_production": monthly_series}


@router.get("/quality")
def quality_analytics(
    project_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if is_customer_user(current_user):
        return {"defect_categories": [], "inspection_results": [], "ncr_status": []}

    def_q = db.query(Defect)
    insp_q = db.query(Inspection)
    ncr_q = db.query(NCRRecord)
    if project_id is not None:
        def_q = def_q.filter(Defect.project_id == project_id)
        insp_q = insp_q.filter(Inspection.project_id == project_id)
        ncr_q = ncr_q.filter(NCRRecord.project_id == project_id)

    cat_counts = defaultdict(int)
    for d in def_q.all():
        cat_counts[d.category] += d.quantity_affected

    insp_counts = defaultdict(int)
    for i in insp_q.all():
        insp_counts[i.result] += 1

    ncr_counts = defaultdict(int)
    for n in ncr_q.all():
        ncr_counts[n.status] += 1

    return {
        "defect_categories": [{"category": k, "count": v} for k, v in sorted(cat_counts.items())],
        "inspection_results": [{"result": k, "count": v} for k, v in insp_counts.items()],
        "ncr_status": [{"status": k, "count": v} for k, v in ncr_counts.items()],
    }


@router.get("/inventory")
def inventory_analytics(
    facility_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if is_customer_user(current_user):
        return {"inventory_distribution": [], "supplier_performance": []}

    inv_q = db.query(InventoryItem)
    if facility_id is not None:
        inv_q = inv_q.filter(InventoryItem.facility_id == facility_id)
    items = inv_q.all()

    by_category = defaultdict(lambda: {"category": "", "total_stock": 0.0, "available_stock": 0.0, "value": 0.0})
    for item in items:
        b = by_category[item.category]
        b["category"] = item.category
        b["total_stock"] += item.total_stock
        b["available_stock"] += item.available_stock
        b["value"] = round(b["value"] + (item.total_stock * item.unit_cost), 2)

    suppliers = db.query(Supplier).order_by(Supplier.performance_score.desc()).limit(10).all()
    supplier_perf = [
        {
            "name": s.name[:20],
            "performance_score": s.performance_score,
            "on_time_rate": s.on_time_rate,
            "quality_rating": s.quality_rating,
        }
        for s in suppliers
    ]
    return {
        "inventory_distribution": list(by_category.values()),
        "supplier_performance": supplier_perf,
    }


@router.get("/shipments")
def shipment_and_rma_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ship_q = db.query(Shipment)
    rma_q = db.query(RMARequest)
    if is_customer_user(current_user):
        ship_q = ship_q.filter(Shipment.customer_id == current_user.customer_id)
        rma_q = rma_q.filter(RMARequest.customer_id == current_user.customer_id)

    ship_status = defaultdict(int)
    for s in ship_q.all():
        ship_status[s.status] += 1

    rma_monthly = defaultdict(int)
    for r in rma_q.all():
        key = r.created_at.strftime("%Y-%m") if r.created_at else "Unknown"
        rma_monthly[key] += 1

    return {
        "shipment_status": [{"status": k, "count": v} for k, v in ship_status.items()],
        "monthly_rma_trend": [{"month": k, "count": v} for k, v in sorted(rma_monthly.items())],
    }


@router.get("/export")
def export_report(
    report_type: str = Query("projects", pattern="^(projects|production|quality|inventory|shipments)$"),
    format: str = Query("csv", pattern="^(csv|xlsx)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    headers = []
    rows = []

    if report_type == "projects":
        headers = ["Project Code", "Name", "Customer", "Stage", "Status", "Priority", "Progress %", "Expected End"]
        q = db.query(Project).options(joinedload(Project.customer))
        if is_customer_user(current_user):
            q = q.filter(Project.customer_id == current_user.customer_id)
        for p in q.all():
            rows.append([
                p.project_code,
                p.name,
                p.customer.name if p.customer else "",
                p.stage,
                p.status,
                p.priority,
                p.progress_percentage,
                str(p.expected_end_date or ""),
            ])
    elif report_type == "production":
        headers = ["Date", "Shift", "Project", "Work Order", "Planned", "Actual", "Good", "Defective", "Rework"]
        q = db.query(ProductionRecord).join(Project).options(joinedload(ProductionRecord.project), joinedload(ProductionRecord.work_order))
        if is_customer_user(current_user):
            q = q.filter(Project.customer_id == current_user.customer_id)
        for r in q.all():
            rows.append([
                str(r.production_date),
                r.shift,
                r.project.name if r.project else "",
                r.work_order.work_order_number if r.work_order else "",
                r.planned_quantity,
                r.actual_quantity,
                r.good_units,
                r.defective_quantity,
                r.rework_quantity,
            ])
    elif report_type == "quality":
        headers = ["Defect Code", "Category", "Severity", "Station", "Status", "Qty Affected", "Date Reported"]
        if not is_customer_user(current_user):
            for d in db.query(Defect).all():
                rows.append([
                    d.defect_code,
                    d.category,
                    d.severity,
                    d.station or "",
                    d.resolution_status,
                    d.quantity_affected,
                    str(d.date_reported),
                ])
    elif report_type == "inventory":
        headers = ["SKU", "Name", "Category", "Total Stock", "Allocated", "Available", "Minimum", "Unit Cost"]
        if not is_customer_user(current_user):
            for i in db.query(InventoryItem).all():
                rows.append([
                    i.sku,
                    i.name,
                    i.category,
                    i.total_stock,
                    i.allocated_stock,
                    i.available_stock,
                    i.minimum_stock,
                    i.unit_cost,
                ])
    elif report_type == "shipments":
        headers = ["Shipment #", "Carrier", "Tracking #", "Origin", "Destination", "Status", "Expected Delivery"]
        q = db.query(Shipment)
        if is_customer_user(current_user):
            q = q.filter(Shipment.customer_id == current_user.customer_id)
        for s in q.all():
            rows.append([
                s.shipment_number,
                s.carrier,
                s.tracking_number or "",
                s.origin or "",
                s.destination or "",
                s.status,
                str(s.expected_delivery_date or ""),
            ])

    if format == "xlsx":
        wb = Workbook()
        ws = wb.active
        ws.title = report_type.capitalize()
        ws.append(headers)
        for row in rows:
            ws.append(row)
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        return StreamingResponse(
            buf,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="factoryiq_{report_type}_report.xlsx"'},
        )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    writer.writerows(rows)
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="factoryiq_{report_type}_report.csv"'},
    )
