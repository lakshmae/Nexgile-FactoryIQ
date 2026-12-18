from collections import defaultdict
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import (
    INTERNAL_ROLES,
    ROLE_PRODUCTION_MANAGER,
    ROLE_PRODUCTION_OPERATOR,
    ROLE_SUPER_ADMIN,
    is_customer_user,
    require_roles,
)
from app.models.production import ProductionLine, ProductionRecord, WorkOrder
from app.models.project import Project
from app.models.user import User
from app.schemas.production import (
    ProductionLineCreate,
    ProductionLineOut,
    ProductionLineUpdate,
    ProductionRecordCreate,
    ProductionRecordOut,
    ProductionRecordUpdate,
)
from app.services.notification_service import notify_roles
from app.utils.calculations import calculate_production_metrics
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api/production", tags=["Production"])


def _serialize_record(r: ProductionRecord) -> ProductionRecordOut:
    metrics = calculate_production_metrics(
        r.planned_quantity, r.actual_quantity, r.good_units, r.defective_quantity
    )
    return ProductionRecordOut(
        id=r.id,
        project_id=r.project_id,
        work_order_id=r.work_order_id,
        facility_id=r.facility_id,
        production_line_id=r.production_line_id,
        shift=r.shift,
        production_date=r.production_date,
        planned_quantity=r.planned_quantity,
        actual_quantity=r.actual_quantity,
        wip_quantity=r.wip_quantity,
        good_units=r.good_units,
        defective_quantity=r.defective_quantity,
        rework_quantity=r.rework_quantity,
        operator_id=r.operator_id,
        notes=r.notes,
        created_at=r.created_at,
        updated_at=r.updated_at,
        project_name=r.project.name if r.project else None,
        work_order_number=r.work_order.work_order_number if r.work_order else None,
        facility_name=r.facility.name if r.facility else None,
        line_name=r.production_line.name if r.production_line else None,
        achievement_pct=metrics["production_achievement_pct"],
        defect_rate_pct=metrics["defect_rate_pct"],
        yield_pct=metrics["yield_pct"],
    )


@router.get("/lines", response_model=list[ProductionLineOut])
def list_production_lines(
    facility_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(ProductionLine).options(joinedload(ProductionLine.facility))
    if facility_id is not None:
        query = query.filter(ProductionLine.facility_id == facility_id)
    lines = query.order_by(ProductionLine.id.asc()).all()

    line_totals = dict(
        db.query(
            ProductionRecord.production_line_id,
            func.avg(ProductionRecord.actual_quantity),
        )
        .group_by(ProductionRecord.production_line_id)
        .all()
    )
    results = []
    for line in lines:
        avg_out = float(line_totals.get(line.id) or 0.0)
        util = round(min(100.0, (avg_out / line.daily_capacity) * 100.0), 2) if line.daily_capacity > 0 else 0.0
        results.append(
            ProductionLineOut(
                id=line.id,
                line_code=line.line_code,
                name=line.name,
                facility_id=line.facility_id,
                hourly_capacity=line.hourly_capacity,
                daily_capacity=line.daily_capacity,
                status=line.status,
                supervisor_name=line.supervisor_name,
                created_at=line.created_at,
                updated_at=line.updated_at,
                facility_name=line.facility.name if line.facility else None,
                utilization_pct=util,
            )
        )
    return results


@router.post("/lines", response_model=ProductionLineOut, status_code=status.HTTP_201_CREATED)
def create_production_line(
    payload: ProductionLineCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_PRODUCTION_MANAGER)),
):
    if db.query(ProductionLine).filter(ProductionLine.line_code == payload.line_code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Line code already exists.")
    line = ProductionLine(**payload.model_dump())
    db.add(line)
    db.commit()
    line = db.query(ProductionLine).options(joinedload(ProductionLine.facility)).filter(ProductionLine.id == line.id).first()
    return ProductionLineOut(
        id=line.id,
        line_code=line.line_code,
        name=line.name,
        facility_id=line.facility_id,
        hourly_capacity=line.hourly_capacity,
        daily_capacity=line.daily_capacity,
        status=line.status,
        supervisor_name=line.supervisor_name,
        created_at=line.created_at,
        updated_at=line.updated_at,
        facility_name=line.facility.name if line.facility else None,
        utilization_pct=0.0,
    )


@router.put("/lines/{line_id}", response_model=ProductionLineOut)
def update_production_line(
    line_id: int,
    payload: ProductionLineUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_PRODUCTION_MANAGER)),
):
    line = db.query(ProductionLine).filter(ProductionLine.id == line_id).first()
    if not line:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Production line not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(line, k, v)
    db.commit()
    line = db.query(ProductionLine).options(joinedload(ProductionLine.facility)).filter(ProductionLine.id == line_id).first()
    return ProductionLineOut(
        id=line.id,
        line_code=line.line_code,
        name=line.name,
        facility_id=line.facility_id,
        hourly_capacity=line.hourly_capacity,
        daily_capacity=line.daily_capacity,
        status=line.status,
        supervisor_name=line.supervisor_name,
        created_at=line.created_at,
        updated_at=line.updated_at,
        facility_name=line.facility.name if line.facility else None,
        utilization_pct=0.0,
    )


@router.get("")
def list_production_records(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    project_id: Optional[int] = None,
    facility_id: Optional[int] = None,
    production_line_id: Optional[int] = None,
    shift: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(ProductionRecord)
        .join(Project, ProductionRecord.project_id == Project.id)
        .options(
            joinedload(ProductionRecord.project),
            joinedload(ProductionRecord.work_order),
            joinedload(ProductionRecord.facility),
            joinedload(ProductionRecord.production_line),
        )
    )
    if is_customer_user(current_user):
        query = query.filter(Project.customer_id == current_user.customer_id)
    if project_id is not None:
        query = query.filter(ProductionRecord.project_id == project_id)
    if facility_id is not None:
        query = query.filter(ProductionRecord.facility_id == facility_id)
    if production_line_id is not None:
        query = query.filter(ProductionRecord.production_line_id == production_line_id)
    if shift:
        query = query.filter(ProductionRecord.shift == shift)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter((Project.name.ilike(term)) | (ProductionRecord.notes.ilike(term)))

    query = query.order_by(ProductionRecord.production_date.desc(), ProductionRecord.id.desc())
    return paginate_query(query, page, page_size, _serialize_record)


@router.post("", response_model=ProductionRecordOut, status_code=status.HTTP_201_CREATED)
def create_production_record(
    payload: ProductionRecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_PRODUCTION_MANAGER, ROLE_PRODUCTION_OPERATOR)),
):
    wo = db.query(WorkOrder).filter(WorkOrder.id == payload.work_order_id).first()
    if not wo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work order not found.")

    good_units = (
        payload.good_units
        if payload.good_units is not None
        else max(0, payload.actual_quantity - payload.defective_quantity)
    )
    data = payload.model_dump()
    data["good_units"] = good_units
    if data["operator_id"] is None:
        data["operator_id"] = current_user.id

    record = ProductionRecord(**data)
    db.add(record)

    # Update work order completed quantity
    wo.completed_quantity = wo.completed_quantity + good_units
    if wo.completed_quantity >= wo.target_quantity and wo.target_quantity > 0:
        wo.status = "Completed"
        wo.stage = "Completed"
    elif wo.status == "Planned":
        wo.status = "In Progress"

    db.commit()

    metrics = calculate_production_metrics(
        record.planned_quantity, record.actual_quantity, record.good_units, record.defective_quantity
    )
    if metrics["production_achievement_pct"] < 80.0 and record.planned_quantity > 0:
        notify_roles(
            db,
            ["Production Manager", "Project Manager"],
            title=f"Production Target Deviation on {wo.work_order_number}",
            message=f"Achievement was {metrics['production_achievement_pct']}% ({record.actual_quantity}/{record.planned_quantity}) on {record.shift}.",
            category="production_deviation",
            severity="warning",
            related_entity_type="production_record",
            related_entity_id=record.id,
            link_path="/production",
        )

    record = (
        db.query(ProductionRecord)
        .options(
            joinedload(ProductionRecord.project),
            joinedload(ProductionRecord.work_order),
            joinedload(ProductionRecord.facility),
            joinedload(ProductionRecord.production_line),
        )
        .filter(ProductionRecord.id == record.id)
        .first()
    )
    return _serialize_record(record)


@router.put("/{record_id}", response_model=ProductionRecordOut)
def update_production_record(
    record_id: int,
    payload: ProductionRecordUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_PRODUCTION_MANAGER, ROLE_PRODUCTION_OPERATOR)),
):
    record = db.query(ProductionRecord).filter(ProductionRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Production record not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(record, k, v)
    if payload.good_units is None and (payload.actual_quantity is not None or payload.defective_quantity is not None):
        record.good_units = max(0, record.actual_quantity - record.defective_quantity)
    db.commit()
    record = (
        db.query(ProductionRecord)
        .options(
            joinedload(ProductionRecord.project),
            joinedload(ProductionRecord.work_order),
            joinedload(ProductionRecord.facility),
            joinedload(ProductionRecord.production_line),
        )
        .filter(ProductionRecord.id == record_id)
        .first()
    )
    return _serialize_record(record)


@router.delete("/{record_id}")
def delete_production_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_PRODUCTION_MANAGER)),
):
    record = db.query(ProductionRecord).filter(ProductionRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Production record not found.")
    db.delete(record)
    db.commit()
    return {"message": "Production record deleted."}


@router.get("/summary")
def get_production_summary(
    facility_id: Optional[int] = None,
    project_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(ProductionRecord)
        .join(Project, ProductionRecord.project_id == Project.id)
        .options(joinedload(ProductionRecord.facility), joinedload(ProductionRecord.production_line))
    )
    if is_customer_user(current_user):
        query = query.filter(Project.customer_id == current_user.customer_id)
    if facility_id is not None:
        query = query.filter(ProductionRecord.facility_id == facility_id)
    if project_id is not None:
        query = query.filter(ProductionRecord.project_id == project_id)

    records = query.all()
    total_planned = sum(r.planned_quantity for r in records)
    total_actual = sum(r.actual_quantity for r in records)
    total_wip = sum(r.wip_quantity for r in records)
    total_good = sum(r.good_units for r in records)
    total_defective = sum(r.defective_quantity for r in records)
    total_rework = sum(r.rework_quantity for r in records)
    metrics = calculate_production_metrics(total_planned, total_actual, total_good, total_defective)

    by_shift = defaultdict(lambda: {"planned": 0, "actual": 0, "good": 0, "defective": 0})
    by_site = defaultdict(lambda: {"planned": 0, "actual": 0, "good": 0, "defective": 0})
    by_line = defaultdict(lambda: {"planned": 0, "actual": 0, "good": 0, "defective": 0})
    by_month = defaultdict(lambda: {"planned": 0, "actual": 0, "good": 0, "defective": 0})

    for r in records:
        for bucket, key in [
            (by_shift, r.shift),
            (by_site, r.facility.name if r.facility else "Unassigned"),
            (by_line, r.production_line.name if r.production_line else "Unassigned"),
            (by_month, r.production_date.strftime("%Y-%m")),
        ]:
            bucket[key]["planned"] += r.planned_quantity
            bucket[key]["actual"] += r.actual_quantity
            bucket[key]["good"] += r.good_units
            bucket[key]["defective"] += r.defective_quantity

    return {
        "kpis": {
            "total_target": total_planned,
            "actual_production": total_actual,
            "wip": total_wip,
            "good_units": total_good,
            "defective_units": total_defective,
            "rework_quantity": total_rework,
            "efficiency_pct": metrics["production_achievement_pct"],
            "defect_rate_pct": metrics["defect_rate_pct"],
            "yield_pct": metrics["yield_pct"],
        },
        "by_shift": [{"shift": k, **v} for k, v in sorted(by_shift.items())],
        "by_site": [{"site": k, **v} for k, v in sorted(by_site.items())],
        "by_line": [{"line": k, **v} for k, v in sorted(by_line.items())],
        "by_month": [{"month": k, **v} for k, v in sorted(by_month.items())],
    }
