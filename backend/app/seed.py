import logging
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from app.config import get_settings
from app.database import SessionLocal
from app.dependencies.auth import get_password_hash
from app.dependencies.permissions import ALL_ROLES
from app.init_db import init_db
from app.models import (
    Audit,
    CAPARecord,
    Certification,
    Comment,
    Customer,
    Defect,
    Document,
    DocumentApproval,
    DocumentVersion,
    Facility,
    Forecast,
    Inspection,
    InventoryItem,
    InventoryTransaction,
    KnowledgeArticle,
    Milestone,
    NCRRecord,
    Notification,
    ProductionLine,
    ProductionRecord,
    Project,
    ProjectMember,
    PurchaseOrder,
    PurchaseOrderItem,
    RepairCase,
    RMARequest,
    Role,
    Shipment,
    SparePart,
    SparePartOrder,
    Supplier,
    User,
    WarrantyClaim,
    WorkOrder,
)

logger = logging.getLogger(__name__)
settings = get_settings()

ROLE_DESCRIPTIONS = {
    "Super Admin": "Full administrative access across all facilities, customers, users, and modules.",
    "Customer": "External customer organization access scoped strictly to permitted projects, shipments, approved docs, and RMAs.",
    "Engineering Manager": "Manages BOMs, engineering drawings, specifications, ECOs, and R&D/NPI readiness.",
    "Project Manager": "Oversees project portfolios, milestones, schedules, and cross-functional delivery.",
    "Production Manager": "Manages work orders, production lines, factory capacity, and shift output.",
    "Production Operator": "Records shift production quantities, WIP, and inline inspection checks.",
    "Quality Manager": "Oversees quality inspections, NCRs, CAPAs, certifications, and compliance audits.",
    "Quality Engineer": "Executes inspections, logs defects, investigates NCRs, and drives CAPA verification.",
    "Supply Chain Manager": "Manages suppliers, purchase orders, inventory levels, and material forecasting.",
    "Logistics Manager": "Manages outbound shipments, customs milestones, carriers, and delivery exceptions.",
    "Service Manager": "Oversees customer RMA approvals, repair quotations, warranty claims, and spare parts.",
    "Service Engineer": "Performs diagnostics, repair activities, final testing, and spare part fulfillment.",
}


def seed_database(force_reset: bool = False) -> dict:
    init_db()
    db = SessionLocal()
    try:
        if db.query(Role).count() > 0 and not force_reset:
            logger.info("Database already seeded (%d users). Skipping.", db.query(User).count())
            return {"seeded": False, "message": "Database already contains data."}

        # 1. Seed 12 Roles
        roles = {}
        for rname in ALL_ROLES:
            role = Role(name=rname, description=ROLE_DESCRIPTIONS.get(rname, rname), permissions=rname)
            db.add(role)
            db.flush()
            roles[rname] = role

        # 2. Seed 5 Manufacturing Facilities
        facility_specs = [
            ("FAC-AUS", "Austin Precision Plant", "1400 Tech Ridge Blvd", "Austin", "USA", "Elena Vance", 2400),
            ("FAC-DET", "Detroit Powertrain Hub", "890 Industrial Pkwy", "Detroit", "USA", "Marcus Thorne", 3200),
            ("FAC-MUC", "Munich Mechatronics Center", "Carl-Zeiss-Ring 18", "Munich", "Germany", "Lukas Weber", 1800),
            ("FAC-PEN", "Penang Electronics Assembly", "Bayan Lepas FIZ Phase 4", "Penang", "Malaysia", "Mei Lin Tan", 4200),
            ("FAC-MTY", "Monterrey Aerospace Works", "Parque Industrial Apodaca", "Monterrey", "Mexico", "Carlos Mendez", 2100),
        ]
        facilities = []
        for code, name, loc, city, country, mgr, cap in facility_specs:
            f = Facility(
                code=code,
                name=name,
                location=loc,
                city=city,
                country=country,
                manager_name=mgr,
                capacity_units_per_day=cap,
                status="Operational",
            )
            db.add(f)
            db.flush()
            facilities.append(f)

        # 3. Seed 2 Customer Organizations
        cust1 = Customer(
            code="CUST-VOLT",
            name="VoltDrive Mobility Corp",
            industry="Electric Vehicles & Power Electronics",
            contact_name="Claire Sterling",
            contact_email="claire.sterling@voltdrive.example",
            contact_phone="+1-512-555-0144",
            address="2100 Innovation Way, San Jose, CA",
            country="USA",
            status="Active",
        )
        cust2 = Customer(
            code="CUST-AERO",
            name="Aetherion Avionics Systems",
            industry="Aerospace & Defense Instrumentation",
            contact_name="Henrik Lindqvist",
            contact_email="h.lindqvist@aetherion.example",
            contact_phone="+46-8-555-0192",
            address="Kista Science Tower 4, Stockholm",
            country="Sweden",
            status="Active",
        )
        db.add_all([cust1, cust2])
        db.flush()
        customers = [cust1, cust2]

        # 4. Seed 13 Users (1 Super Admin + 2 Customer accounts + 10 other roles = 13 users covering all 12 roles)
        default_pw = get_password_hash("FactoryIQ@2026")
        user_specs = [
            ("admin", "admin@factoryiq.local", "Alex Mercer", "Super Admin", None, facilities[0].id, "Executive Ops"),
            ("customer_volt", "claire@voltdrive.example", "Claire Sterling", "Customer", cust1.id, None, "Client Portal"),
            ("customer_aero", "henrik@aetherion.example", "Henrik Lindqvist", "Customer", cust2.id, None, "Client Portal"),
            ("eng_mgr", "eng.manager@factoryiq.local", "Dr. Maya Lin", "Engineering Manager", None, facilities[0].id, "R&D Engineering"),
            ("pm_lead", "pm.lead@factoryiq.local", "Jordan Brooks", "Project Manager", None, facilities[0].id, "Program Management"),
            ("prod_mgr", "prod.manager@factoryiq.local", "David Kovács", "Production Manager", None, facilities[1].id, "Manufacturing"),
            ("prod_op", "operator@factoryiq.local", "Samir Patel", "Production Operator", None, facilities[1].id, "Assembly Line"),
            ("qa_mgr", "qa.manager@factoryiq.local", "Rachel Foster", "Quality Manager", None, facilities[0].id, "Quality Assurance"),
            ("qa_eng", "qa.engineer@factoryiq.local", "Liam O'Connor", "Quality Engineer", None, facilities[2].id, "Quality Engineering"),
            ("scm_mgr", "scm.manager@factoryiq.local", "Priya Nair", "Supply Chain Manager", None, facilities[3].id, "Procurement"),
            ("log_mgr", "logistics.manager@factoryiq.local", "Mateo Silva", "Logistics Manager", None, facilities[4].id, "Global Logistics"),
            ("svc_mgr", "service.manager@factoryiq.local", "Hannah Abbott", "Service Manager", None, facilities[0].id, "After-Sales"),
            ("svc_eng", "service.engineer@factoryiq.local", "Noah Takahashi", "Service Engineer", None, facilities[0].id, "Field & Repair"),
        ]
        users_by_role = {}
        all_users = []
        for uname, email, fname, rname, cid, fid, dept in user_specs:
            u = User(
                username=uname,
                email=email,
                full_name=fname,
                hashed_password=default_pw,
                role_id=roles[rname].id,
                customer_id=cid,
                facility_id=fid,
                department=dept,
                phone="+1-800-555-0100",
                is_active=True,
            )
            db.add(u)
            db.flush()
            users_by_role.setdefault(rname, []).append(u)
            all_users.append(u)

        # 5. Seed Production Lines (10 lines across 5 facilities)
        lines = []
        for idx, fac in enumerate(facilities):
            for sub in (1, 2):
                line = ProductionLine(
                    line_code=f"LINE-{fac.code.split('-')[1]}-{sub}",
                    name=f"{fac.city} Line {sub}",
                    facility_id=fac.id,
                    hourly_capacity=80 + idx * 10,
                    daily_capacity=1200 + idx * 150,
                    status="Active" if not (idx == 2 and sub == 2) else "Maintenance",
                    supervisor_name=f"Supervisor {fac.city} #{sub}",
                )
                db.add(line)
                db.flush()
                lines.append(line)

        # 6. Seed 15 Projects
        today = date.today()
        project_statuses = ["On Track", "On Track", "At Risk", "Delayed", "Completed"]
        project_stages = ["R&D", "NPI", "Production", "Production", "After-Sales"]
        priorities = ["High", "Critical", "Medium", "High", "Low"]
        project_names = [
            "800V SiC Traction Inverter",
            "Liquid-Cooled BMS Module Gen4",
            "Avionics Flight Control Actuator",
            "Cockpit OLED Display Harness",
            "High-Density DC-DC Converter",
            "Telemetry Edge Gateway Unit",
            "Carbon-Composite Motor Housing",
            "Solid-State Relay Array",
            "Precision Gimbal Servo Drive",
            "Battery Thermal Management Manifold",
            "Autonomous Sensor Fusion ECU",
            "Redundant Power Distribution Box",
            "High-Altitude Pressure Transducer",
            "Fast-Charge Connector Assembly",
            "Next-Gen Cabin Environmental Controller",
        ]
        projects = []
        pm_user = users_by_role["Project Manager"][0]
        eng_user = users_by_role["Engineering Manager"][0]
        for i, pname in enumerate(project_names):
            cust = customers[i % 2]
            fac = facilities[i % len(facilities)]
            st = project_statuses[i % len(project_statuses)]
            progress = 100.0 if st == "Completed" else round(28.0 + (i * 4.5) % 68, 1)
            proj = Project(
                project_code=f"PRJ-2026-{101 + i}",
                name=pname,
                customer_id=cust.id,
                description=f"End-to-end {project_stages[i % 5]} program for {cust.name} at {fac.name}.",
                project_manager_id=pm_user.id,
                facility_id=fac.id,
                start_date=today - timedelta(days=90 - i * 3),
                expected_end_date=today + timedelta(days=30 + i * 7),
                actual_end_date=(today - timedelta(days=5)) if st == "Completed" else None,
                status=st,
                priority=priorities[i % len(priorities)],
                progress_percentage=progress,
                stage=project_stages[i % len(project_stages)],
                history_notes="Initialized from NPI gate review.",
            )
            db.add(proj)
            db.flush()
            projects.append(proj)
            db.add(ProjectMember(project_id=proj.id, user_id=pm_user.id, project_role="Project Lead"))
            db.add(ProjectMember(project_id=proj.id, user_id=eng_user.id, project_role="Engineering Lead"))

        # 7. Seed 30 Milestones (2 per project)
        milestones = []
        for i, proj in enumerate(projects):
            m1 = Milestone(
                project_id=proj.id,
                title="Design Freeze & BOM Release",
                description="Complete CAD/BOM sign-off and ECO baseline.",
                owner_id=eng_user.id,
                planned_date=today - timedelta(days=20 - i),
                actual_date=today - timedelta(days=19 - i) if i % 3 != 0 else None,
                status="Completed" if i % 3 != 0 else ("Overdue" if i % 2 == 0 else "In Progress"),
            )
            db.add(m1)
            db.flush()
            m2 = Milestone(
                project_id=proj.id,
                title="PVT Pilot Run & PPAP Sign-off",
                description="Production validation run and quality compliance approval.",
                owner_id=pm_user.id,
                planned_date=today + timedelta(days=10 + i * 2) if i % 4 != 0 else today - timedelta(days=3),
                actual_date=today - timedelta(days=2) if proj.status == "Completed" else None,
                status="Completed" if proj.status == "Completed" else ("Overdue" if i % 4 == 0 else "In Progress"),
                dependency_milestone_id=m1.id,
            )
            db.add(m2)
            db.flush()
            milestones.extend([m1, m2])

        # 8. Seed 25 Work Orders
        work_orders = []
        op_user = users_by_role["Production Operator"][0]
        wo_stages = ["Queued", "Assembly", "Testing", "Packaging", "Completed"]
        wo_statuses = ["Planned", "In Progress", "In Progress", "Delayed", "Completed"]
        for i in range(25):
            proj = projects[i % len(projects)]
            line = lines[i % len(lines)]
            target = 200 + (i % 5) * 100
            st = wo_statuses[i % len(wo_statuses)]
            completed = target if st == "Completed" else int(target * (0.25 + (i % 4) * 0.18))
            wo = WorkOrder(
                work_order_number=f"WO-26-{1001 + i}",
                project_id=proj.id,
                facility_id=line.facility_id,
                production_line_id=line.id,
                product_name=proj.name,
                part_number=f"PN-{5000 + i}",
                target_quantity=target,
                completed_quantity=completed,
                stage=wo_stages[i % len(wo_stages)],
                status=st,
                cycle_time_minutes=round(12.5 + (i % 6) * 2.2, 1),
                bottleneck_notes="AOI inspection queue" if st == "Delayed" else None,
                planned_start=today - timedelta(days=25 - i),
                planned_end=today + timedelta(days=15 + i),
                assigned_operator_id=op_user.id,
            )
            db.add(wo)
            db.flush()
            work_orders.append(wo)

        # 9. Seed 100 Production Records
        shifts = ["Shift A", "Shift B", "Shift C"]
        for i in range(100):
            wo = work_orders[i % len(work_orders)]
            planned = 120 + (i % 4) * 30
            actual = int(planned * (0.82 + (i % 5) * 0.04))
            defective = max(1, int(actual * (0.015 + (i % 4) * 0.008)))
            good = max(0, actual - defective)
            rework = max(0, defective // 2)
            rec = ProductionRecord(
                project_id=wo.project_id,
                work_order_id=wo.id,
                facility_id=wo.facility_id,
                production_line_id=wo.production_line_id,
                shift=shifts[i % 3],
                production_date=today - timedelta(days=(i % 60)),
                planned_quantity=planned,
                actual_quantity=actual,
                wip_quantity=15 + (i % 20),
                good_units=good,
                defective_quantity=defective,
                rework_quantity=rework,
                operator_id=op_user.id,
                notes=f"Automated shift log #{i + 1}",
            )
            db.add(rec)

        # 10. Seed 50 Inspections
        qa_eng = users_by_role["Quality Engineer"][0]
        qa_mgr = users_by_role["Quality Manager"][0]
        insp_types = ["Incoming", "In-Line", "Final", "OQC"]
        stations = ["SMT Pick & Place", "Reflow Oven", "AOI Station 2", "Hi-Pot Test", "Final Pack"]
        inspections = []
        for i in range(50):
            wo = work_orders[i % len(work_orders)]
            inspected_qty = 50 + (i % 5) * 10
            failed_qty = 0 if i % 5 != 0 else (2 + i % 4)
            passed_qty = inspected_qty - failed_qty
            res = "Fail" if failed_qty > 3 else ("Conditional" if failed_qty > 0 else "Pass")
            insp = Inspection(
                inspection_number=f"INSP-26-{2001 + i}",
                project_id=wo.project_id,
                work_order_id=wo.id,
                production_line_id=wo.production_line_id,
                inspection_type=insp_types[i % 4],
                station=stations[i % 5],
                inspected_quantity=inspected_qty,
                passed_quantity=passed_qty,
                failed_quantity=failed_qty,
                result=res,
                inspector_id=qa_eng.id,
                notes=f"Standard lot inspection #{i + 1}",
                inspection_date=today - timedelta(days=i % 45),
            )
            db.add(insp)
            db.flush()
            inspections.append(insp)

        # 11. Seed 20 Defects
        defect_cats = ["Solder Bridge", "Dimensional Tolerance", "Torque Variance", "Firmware Flash Error", "Cosmetic Scratch"]
        severities = ["Low", "Medium", "High", "Critical"]
        defects = []
        for i in range(20):
            wo = work_orders[i % len(work_orders)]
            d = Defect(
                defect_code=f"DEF-26-{301 + i}",
                project_id=wo.project_id,
                work_order_id=wo.id,
                inspection_id=inspections[i].id,
                category=defect_cats[i % len(defect_cats)],
                description=f"Detected {defect_cats[i % len(defect_cats)].lower()} during {stations[i % 5]} check.",
                severity=severities[i % 4],
                station=stations[i % 5],
                date_reported=today - timedelta(days=i * 2),
                assigned_engineer_id=qa_eng.id,
                resolution_status="Closed" if i % 3 == 0 else ("Investigating" if i % 2 == 0 else "Open"),
                quantity_affected=1 + (i % 5),
            )
            db.add(d)
            db.flush()
            defects.append(d)

        # 12. Seed 10 NCR Records
        ncrs = []
        ncr_statuses = ["Open", "Contained", "CAPA Initiated", "Closed"]
        for i in range(10):
            d = defects[i]
            st = ncr_statuses[i % 4]
            ncr = NCRRecord(
                ncr_number=f"NCR-26-{401 + i}",
                project_id=d.project_id,
                work_order_id=d.work_order_id,
                defect_id=d.id,
                title=f"Non-Conformance: {d.category} on {d.station}",
                defect_details=d.description,
                affected_product=work_orders[i].product_name,
                affected_quantity=d.quantity_affected * 2,
                containment_actions="Quarantined suspect lot in MRB cage and executed 100% screening.",
                responsible_user_id=qa_mgr.id,
                status=st,
                severity="Critical" if i % 3 == 0 else "Major",
                closed_at=datetime.now(timezone.utc) if st == "Closed" else None,
            )
            db.add(ncr)
            db.flush()
            ncrs.append(ncr)

        # 13. Seed 8 CAPA Records
        for i in range(8):
            ncr = ncrs[i]
            capa = CAPARecord(
                capa_number=f"CAPA-26-{501 + i}",
                ncr_id=ncr.id,
                project_id=ncr.project_id,
                title=f"Corrective Plan for {ncr.ncr_number}",
                root_cause_analysis="Thermal profile drift on reflow zone 3 combined with stencil wear.",
                five_why_analysis="1. Solder bridge occurred -> 2. Excess paste deposit -> 3. Stencil aperture worn -> 4. Cleaning interval exceeded -> 5. PM counter alert missing.",
                fishbone_analysis="Machine: Reflow profile | Method: Stencil wipe interval | Material: Paste viscosity | Measurement: SPI threshold",
                corrective_actions="Replace stencil, recalibrate SPI, and reset reflow zone 3 PID loop.",
                preventive_actions="Enforce automated cycle-count lockout in MES every 250 boards.",
                owner_id=qa_eng.id,
                due_date=today + timedelta(days=14 - i * 2),
                verification_status="Verified" if i % 3 == 0 else "In Progress",
                effectiveness_notes="30-lot post-implementation audit showed 0 recurrence." if i % 3 == 0 else None,
                status="Closed" if i % 3 == 0 else "In Progress",
            )
            db.add(capa)

        # 14. Seed Certifications (ISO, IATF, AS, EN, IRIS, NADCAP, FDA) & Audits
        cert_specs = [
            ("ISO 9001:2015 Quality Management", "CERT-ISO9001-01", "ISO", "BSI Group", facilities[0].id, 365),
            ("IATF 16949 Automotive QMS", "CERT-IATF-02", "IATF", "TUV Rheinland", facilities[1].id, 25),
            ("AS9100D Aerospace Quality", "CERT-AS9100-03", "AS", "PRI Registrar", facilities[4].id, 240),
            ("EN 9100 European Aerospace", "CERT-EN9100-04", "EN", "DEKRA", facilities[2].id, 180),
            ("IRIS ISO/TS 22163 Rail Standard", "CERT-IRIS-05", "IRIS", "Bureau Veritas", facilities[2].id, 20),
            ("NADCAP Electronics & Soldering", "CERT-NADCAP-06", "NADCAP", "PRI", facilities[3].id, 300),
            ("FDA 21 CFR Part 820 Medical Device QSR", "CERT-FDA820-07", "FDA", "US FDA / UL", facilities[0].id, 420),
        ]
        for cname, cnum, cat, org, fid, days_left in cert_specs:
            db.add(
                Certification(
                    name=cname,
                    certification_number=cnum,
                    category=cat,
                    issuing_organization=org,
                    facility_id=fid,
                    issue_date=today - timedelta(days=365),
                    expiry_date=today + timedelta(days=days_left),
                    renewal_status="Expiring Soon" if days_left <= 45 else "Active",
                )
            )

        for i in range(5):
            db.add(
                Audit(
                    audit_number=f"AUD-26-{601 + i}",
                    title=f"Q{(i % 4) + 1} Process Compliance Audit - {facilities[i].city}",
                    audit_type="Internal" if i % 2 == 0 else "Customer",
                    facility_id=facilities[i].id,
                    project_id=projects[i].id,
                    auditor_id=qa_mgr.id,
                    scheduled_date=today - timedelta(days=15 - i * 5),
                    completed_date=today - timedelta(days=12 - i * 5) if i < 3 else None,
                    checklist_summary="ESD control, calibration logs, traceability, FIFO compliance",
                    findings="Minor torque calibration sticker update needed on Station 4" if i < 3 else None,
                    corrective_actions="Updated calibration label workflow" if i < 3 else None,
                    status="Closed" if i < 2 else ("Findings Open" if i == 2 else "Scheduled"),
                    score=94.5 if i < 3 else None,
                )
            )

        # 15. Seed 10 Suppliers
        supplier_specs = [
            ("SUP-INF", "Infineon Power Semi GmbH", "Semiconductors", "Germany", 18, 96.5, 95.0, 98.0),
            ("SUP-TEX", "Apex Precision Machining", "CNC Housings", "USA", 12, 92.0, 91.5, 94.0),
            ("SUP-MUR", "Murata Passive Components", "Passives & MLCC", "Japan", 21, 97.2, 96.8, 98.5),
            ("SUP-AMP", "Amphenol Interconnects", "Connectors & Harnesses", "USA", 10, 94.0, 93.0, 95.5),
            ("SUP-ROG", "Rogers Thermal Substrates", "PCB Materials", "USA", 14, 91.5, 90.0, 94.2),
            ("SUP-BOS", "Bosch Rexroth Actuators", "Motion & Servos", "Germany", 25, 95.1, 94.0, 96.7),
            ("SUP-SHN", "Shenzhen MultiLayer PCB", "Bare PCBs", "China", 16, 88.4, 86.0, 91.0),
            ("SUP-ALV", "Alcoa Specialty Alloys", "Aluminum Extrusions", "Canada", 15, 90.8, 91.0, 92.5),
            ("SUP-HEN", "Henkel Thermal Adhesives", "TIM & Chemicals", "Germany", 9, 93.6, 94.5, 95.0),
            ("SUP-KYM", "Kyocera Ceramic Packaging", "Ceramics", "Japan", 22, 94.9, 93.8, 97.1),
        ]
        suppliers = []
        for code, name, cat, country, lt, perf, otd, qual in supplier_specs:
            s = Supplier(
                supplier_code=code,
                name=name,
                contact_name=f"Account Desk - {code}",
                contact_email=f"orders@{code.lower()}.example",
                contact_phone="+1-888-555-0199",
                country=country,
                category=cat,
                status="Active",
                lead_time_days=lt,
                performance_score=perf,
                on_time_rate=otd,
                quality_rating=qual,
            )
            db.add(s)
            db.flush()
            suppliers.append(s)

        # 16. Seed 30 Inventory Items
        inv_cats = ["Semiconductor", "Mechanical", "PCB & Substrates", "Connectors", "Thermal Material", "Packaging"]
        inv_items = []
        scm_user = users_by_role["Supply Chain Manager"][0]
        for i in range(30):
            sup = suppliers[i % len(suppliers)]
            fac = facilities[i % len(facilities)]
            min_s = 100.0 + (i % 4) * 50.0
            # Make ~6 items intentionally low stock for alert visibility
            total_s = float(80 + i * 5) if i % 5 == 0 else float(400 + i * 25)
            alloc_s = float(30 + (i % 3) * 20)
            item = InventoryItem(
                sku=f"SKU-FIQ-{1001 + i}",
                name=f"{sup.category.split()[0]} Component Rev-{chr(65 + (i % 4))} #{i + 1}",
                category=inv_cats[i % len(inv_cats)],
                unit_of_measure="pcs" if i % 4 != 0 else "kg",
                facility_id=fac.id,
                supplier_id=sup.id,
                warehouse_location=f"WH-{fac.code.split('-')[1]}-R{(i % 6) + 1}",
                total_stock=total_s,
                allocated_stock=alloc_s,
                minimum_stock=min_s,
                maximum_stock=2000.0,
                unit_cost=round(4.5 + (i % 10) * 6.25, 2),
            )
            db.add(item)
            db.flush()
            inv_items.append(item)
            db.add(
                InventoryTransaction(
                    inventory_item_id=item.id,
                    transaction_type="Stock In",
                    quantity=total_s,
                    previous_stock=0.0,
                    new_stock=total_s,
                    to_location=item.warehouse_location,
                    notes="Initial warehouse stock baseline",
                    performed_by_id=scm_user.id,
                )
            )

        # Forecasts (including a couple of shortage forecasts)
        for i in range(8):
            item = inv_items[i * 3]
            db.add(
                Forecast(
                    project_id=projects[i].id,
                    customer_id=projects[i].customer_id,
                    inventory_item_id=item.id,
                    forecast_period="2027-Q1",
                    expected_demand=item.available_stock + (150.0 if i % 2 == 0 else -50.0),
                    notes="Rolling 90-day MRP customer demand signal",
                    created_by_id=scm_user.id,
                )
            )

        # 17. Seed 20 Purchase Orders
        po_statuses = ["Draft", "Pending", "Approved", "Ordered", "Partially Received", "Completed"]
        for i in range(20):
            sup = suppliers[i % len(suppliers)]
            item = inv_items[i % len(inv_items)]
            qty = 200.0 + (i % 4) * 100.0
            unit_p = item.unit_cost
            st = po_statuses[i % len(po_statuses)]
            po = PurchaseOrder(
                po_number=f"PO-2026-{7001 + i}",
                supplier_id=sup.id,
                project_id=projects[i % len(projects)].id,
                facility_id=facilities[i % len(facilities)].id,
                status=st,
                order_date=today - timedelta(days=30 - i),
                expected_delivery_date=today + timedelta(days=5 + (i % 15)),
                actual_delivery_date=(today - timedelta(days=2)) if st == "Completed" else None,
                total_amount=round(qty * unit_p, 2),
                notes=f"Scheduled procurement for {item.sku}",
                created_by_id=scm_user.id,
                approved_by_id=scm_user.id if st in ("Approved", "Ordered", "Partially Received", "Completed") else None,
            )
            db.add(po)
            db.flush()
            db.add(
                PurchaseOrderItem(
                    purchase_order_id=po.id,
                    inventory_item_id=item.id,
                    material_name=item.name,
                    sku=item.sku,
                    quantity=qty,
                    received_quantity=qty if st == "Completed" else (qty * 0.5 if st == "Partially Received" else 0.0),
                    unit_price=unit_p,
                    total_price=round(qty * unit_p, 2),
                )
            )

        # 18. Seed 20 Shipments
        carriers = ["DHL Express", "FedEx Freight", "UPS Supply Chain", "Maersk Air Cargo", "Kuehne+Nagel"]
        ship_statuses = [
            "Created",
            "Ready for Dispatch",
            "Dispatched",
            "In Transit",
            "Out for Delivery",
            "Delivered",
            "Delivered",
            "Delayed",
        ]
        for i in range(20):
            proj = projects[i % len(projects)]
            wo = work_orders[i % len(work_orders)]
            st = ship_statuses[i % len(ship_statuses)]
            exp_dt = today + timedelta(days=(i % 10) - 3)
            act_dt = exp_dt - timedelta(days=1) if st == "Delivered" else None
            db.add(
                Shipment(
                    shipment_number=f"SHP-26-{8001 + i}",
                    project_id=proj.id,
                    work_order_id=wo.id,
                    customer_id=proj.customer_id,
                    facility_id=proj.facility_id,
                    carrier=carriers[i % len(carriers)],
                    tracking_number=f"TRK{900100 + i * 17}",
                    origin=facilities[i % len(facilities)].city,
                    destination="San Jose, CA" if proj.customer_id == cust1.id else "Stockholm, SE",
                    dispatch_date=today - timedelta(days=8 - (i % 6)),
                    expected_delivery_date=exp_dt,
                    actual_delivery_date=act_dt,
                    status=st,
                    customs_status="Cleared" if st in ("Delivered", "Out for Delivery") else "In Customs Review",
                    customs_milestone="Export declaration validated",
                    delivery_exception="Weather hold at Frankfurt hub" if st == "Delayed" else None,
                    package_count=2 + (i % 6),
                    weight_kg=round(45.0 + i * 8.5, 1),
                )
            )

        # 19. Seed 10 RMA Requests, 10 Repair Cases, 10 Warranty Claims, Spare Parts
        svc_eng = users_by_role["Service Engineer"][0]
        svc_mgr = users_by_role["Service Manager"][0]
        rma_statuses = ["Submitted", "Under Review", "Approved", "In Return Transit", "In Repair", "Completed"]
        rmas = []
        for i in range(10):
            proj = projects[i % len(projects)]
            rma = RMARequest(
                rma_number=f"RMA-26-{9001 + i}",
                customer_id=proj.customer_id,
                project_id=proj.id,
                product_name=proj.name,
                serial_number=f"SN-FIQ-{70000 + i}",
                issue_reason="Intermittent Voltage Fault" if i % 2 == 0 else "Connector Pin Wear",
                issue_description="Unit experienced fault telemetry code E-402 under load.",
                status=rma_statuses[i % len(rma_statuses)],
                return_tracking_number=f"RET-{4400 + i}" if i % 2 == 0 else None,
                assigned_engineer_id=svc_eng.id,
                reviewed_by_id=svc_mgr.id if i % 3 != 0 else None,
                review_notes="Authorized for depot diagnostic evaluation.",
            )
            db.add(rma)
            db.flush()
            rmas.append(rma)

        rep_statuses = ["Open", "Diagnosing", "Quoted", "In Repair", "Testing", "Completed", "Shipped"]
        repairs = []
        for i in range(10):
            rma = rmas[i]
            st = rep_statuses[i % len(rep_statuses)]
            rc = RepairCase(
                case_number=f"REP-26-{9501 + i}",
                rma_id=rma.id,
                customer_id=rma.customer_id,
                technician_id=svc_eng.id,
                product_name=rma.product_name,
                serial_number=rma.serial_number,
                diagnosis="Gate driver capacitor degradation identified on bench test.",
                repair_cost=round(240.0 + i * 35.0, 2),
                quotation_amount=round(380.0 + i * 45.0, 2),
                customer_approval_status="Approved" if i % 2 == 0 else "Pending",
                repair_activities="Replaced gate driver IC and re-torqued busbar.",
                final_test_result="Passed" if st in ("Completed", "Shipped") else "Pending",
                outbound_tracking_number=f"OUT-{8800 + i}" if st == "Shipped" else None,
                status=st,
            )
            db.add(rc)
            db.flush()
            repairs.append(rc)

        war_statuses = ["Submitted", "Under Review", "Approved", "Resolved"]
        for i in range(10):
            proj = projects[i % len(projects)]
            db.add(
                WarrantyClaim(
                    claim_number=f"WRN-26-{3001 + i}",
                    customer_id=proj.customer_id,
                    project_id=proj.id,
                    product_name=proj.name,
                    serial_number=f"SN-FIQ-{70000 + i}",
                    warranty_start_date=today - timedelta(days=300),
                    warranty_end_date=today + timedelta(days=430),
                    claim_date=today - timedelta(days=i * 3),
                    issue_description="Warranty coverage claim for field module replacement.",
                    claim_amount=round(450.0 + i * 50.0, 2),
                    status=war_statuses[i % len(war_statuses)],
                    resolution_notes="Verified within 24-month OEM warranty window.",
                    reviewed_by_id=svc_mgr.id if i % 2 == 0 else None,
                )
            )

        spare_parts = []
        part_specs = [
            ("SP-IGBT-800", "800V SiC Power Module", "Electronics", "800V SiC Traction Inverter", 45, 15, 320.0),
            ("SP-CONN-HV", "HV Waterproof Connector Kit", "Interconnects", "BMS Module Gen4, DC-DC Converter", 120, 30, 48.5),
            ("SP-FAN-12V", "Brushless Cooling Blower", "Thermal", "Liquid-Cooled BMS Module Gen4", 12, 15, 85.0),
            ("SP-ACT-SEAL", "Aerospace Actuator Seal Kit", "Mechanical", "Avionics Flight Control Actuator", 60, 20, 140.0),
            ("SP-ECU-BRD", "Main Control PCB Assembly", "Electronics", "Autonomous Sensor Fusion ECU", 28, 10, 410.0),
        ]
        for pnum, pname, cat, compat, qty, min_q, price in part_specs:
            sp = SparePart(
                part_number=pnum,
                name=pname,
                category=cat,
                compatible_products=compat,
                stock_quantity=qty,
                minimum_stock=min_q,
                unit_price=price,
                warehouse_location="SPARES-AUSTIN-01",
                lead_time_days=5,
            )
            db.add(sp)
            db.flush()
            spare_parts.append(sp)

        for i in range(4):
            sp = spare_parts[i]
            db.add(
                SparePartOrder(
                    order_number=f"SPO-26-{101 + i}",
                    spare_part_id=sp.id,
                    repair_case_id=repairs[i].id,
                    customer_id=repairs[i].customer_id,
                    quantity=2 + i,
                    total_price=round((2 + i) * sp.unit_price, 2),
                    status="Dispatched" if i % 2 == 0 else "Pending",
                    ordered_by_id=svc_eng.id,
                    expected_delivery_date=today + timedelta(days=4),
                )
            )

        # 20. Seed Sample Documents (create real files in uploads/documents)
        doc_dir = settings.upload_path / "documents"
        doc_dir.mkdir(parents=True, exist_ok=True)
        doc_specs = [
            ("BOM-101-REV2", "800V Inverter Master BOM", "BOM", projects[0], "Approved", "2.0", "ECO-2026-014", "item,part_number,qty,uom\nSiC Die,IC-800-01,6,pcs\nBusbar,MECH-BB-02,2,pcs\n"),
            ("DRW-102-REV1", "BMS Liquid Cooling Plate Drawing", "Engineering Drawings", projects[1], "Approved", "1.1", "ECO-2026-019", "CAD Drawing Specification: Aluminum 6061-T6 Manifold Plate, Tolerance +/-0.05mm.\n"),
            ("SPEC-103-REV1", "Flight Actuator Qualification Spec", "Technical Specifications", projects[2], "Pending Approval", "1.0", "ECO-2026-022", "Qualification spec per DO-160G vibration & thermal shock profile.\n"),
            ("QUAL-104-RPT", "Q1 IATF Compliance Inspection Summary", "Quality Reports", projects[0], "Approved", "1.0", None, "Inspection pass rate 98.4% across 24 production lots.\n"),
            ("CERT-105-ISO", "ISO 9001:2015 Factory Certificate", "Certificates", projects[1], "Approved", "1.0", None, "Certificate #CERT-ISO9001-01 issued by BSI Group.\n"),
        ]
        for idx, (dcode, title, cat, proj, st, ver, eco, body) in enumerate(doc_specs):
            fname = f"{dcode.lower()}.txt"
            stored = f"seed_{idx}_{fname}"
            fpath = doc_dir / stored
            fpath.write_text(body, encoding="utf-8")
            doc = Document(
                document_code=dcode,
                title=title,
                category=cat,
                description=f"Controlled {cat} document for {proj.name}.",
                project_id=proj.id,
                owner_id=eng_user.id,
                current_version=ver,
                eco_number=eco,
                eco_notes="Released via ECO board review" if eco else None,
                status=st,
                file_name=fname,
                stored_file_name=stored,
                file_path=f"documents/{stored}",
                mime_type="text/plain",
                file_size_bytes=len(body.encode("utf-8")),
            )
            db.add(doc)
            db.flush()
            db.add(
                DocumentVersion(
                    document_id=doc.id,
                    version_number=ver,
                    file_name=fname,
                    stored_file_name=stored,
                    file_path=f"documents/{stored}",
                    file_size_bytes=len(body.encode("utf-8")),
                    change_summary="Seeded controlled baseline revision",
                    eco_reference=eco,
                    uploaded_by_id=eng_user.id,
                )
            )
            if st == "Approved":
                db.add(
                    DocumentApproval(
                        document_id=doc.id,
                        approver_id=qa_mgr.id,
                        decision="Approved",
                        comments="Verified compliance and released for manufacturing & customer access.",
                    )
                )

        # 21. Seed Comments, Knowledge Base Articles & Notifications
        for i in range(6):
            db.add(
                Comment(
                    project_id=projects[i].id,
                    entity_type="project",
                    entity_id=projects[i].id,
                    author_id=all_users[i % len(all_users)].id,
                    content=f"Reviewed pilot build readiness for {projects[i].project_code}. @Jordan @Maya please confirm AOI fixture schedule.",
                    mentions="@Jordan,@Maya",
                )
            )

        kb_articles = [
            ("SMT Reflow Thermal Profiling SOP", "Manufacturing Procedure", "Maintain peak lead-free SAC305 reflow temperature between 238C and 245C for 45-60 seconds. Verify K-type thermocouples every shift.", "SMT,reflow,SOP"),
            ("NCR Containment & 5-Why Escalation Guide", "Quality Standard", "All critical defects must be quarantined in the MRB cage within 2 hours and linked to an NCR record with immediate 100% lot screening.", "NCR,CAPA,5-Why"),
            ("Customer RMA Packaging & ESD Return Policy", "FAQ", "Customers returning electronic modules must use ESD-shielding bags and include the generated RMA number clearly on the outer shipping label.", "RMA,ESD,customer"),
            ("Operator Training: Hi-Pot Dielectric Testing", "Training", "Verify 1500VDC isolation test pass criteria (<0.5mA leakage) before logging final test pass in Work Order stage.", "testing,training,safety"),
        ]
        for title, cat, content, tags in kb_articles:
            db.add(
                KnowledgeArticle(
                    title=title,
                    category=cat,
                    content=content,
                    tags=tags,
                    is_published=True,
                    author_id=eng_user.id,
                    views_count=24,
                )
            )

        seed_notifications = [
            ("Milestone Delayed: PVT Pilot Run", "Project PRJ-2026-101 milestone passed planned date.", "milestone_delay", "warning", "Project Manager", "/projects/1"),
            ("Low Stock Alert: SKU-FIQ-1001", "Semiconductor Component Rev-A #1 is below minimum stock threshold.", "low_inventory", "warning", "Supply Chain Manager", "/inventory"),
            ("Certification Expiring Soon: IATF 16949", "Certification CERT-IATF-02 expires within 25 days.", "certification_expiry", "critical", "Quality Manager", "/quality"),
            ("New RMA Submitted: RMA-26-9001", "VoltDrive Mobility Corp submitted an RMA for 800V SiC Traction Inverter.", "rma", "info", "Service Manager", "/after-sales"),
            ("Document Approval Pending: SPEC-103-REV1", "Flight Actuator Qualification Spec awaits engineering/quality approval.", "document_approval", "info", "Engineering Manager", "/documents"),
        ]
        for title, msg, cat, sev, role_target, link in seed_notifications:
            for u in users_by_role.get(role_target, []) + users_by_role["Super Admin"]:
                db.add(
                    Notification(
                        user_id=u.id,
                        target_role=role_target,
                        title=title,
                        message=msg,
                        category=cat,
                        severity=sev,
                        link_path=link,
                        is_read=False,
                    )
                )

        db.commit()
        logger.info("Seeded FactoryIQ database successfully!")
        return {"seeded": True, "message": "Database seeded with full interconnected demo dataset."}
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    res = seed_database()
    print(res)
