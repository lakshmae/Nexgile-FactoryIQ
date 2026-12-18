from datetime import date, timedelta
from tests.conftest import auth_headers


def test_health_and_authentication_flows(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    # Invalid login
    bad = client.post("/api/auth/login", json={"username": "test_admin", "password": "wrong"})
    assert bad.status_code == 401

    # Valid login + /me
    headers = auth_headers(client, "test_admin")
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role"]["name"] == "Super Admin"

    # Unauthenticated request rejected
    unauth = client.get("/api/projects")
    assert unauth.status_code == 401


def test_rbac_and_customer_isolation(client, seeded_test_data):
    pm_headers = auth_headers(client, "test_pm")
    op_headers = auth_headers(client, "test_op")
    cust_a_headers = auth_headers(client, "cust_a_user")
    cust_b_headers = auth_headers(client, "cust_b_user")

    # Create project for Customer A and Customer B
    pa = client.post(
        "/api/projects",
        headers=pm_headers,
        json={
            "project_code": "PRJ-ALPHA-1",
            "name": "Alpha Power Inverter",
            "customer_id": seeded_test_data["cust_a_id"],
            "facility_id": seeded_test_data["facility_id"],
            "status": "On Track",
            "priority": "High",
            "progress_percentage": 45,
            "stage": "NPI",
        },
    )
    assert pa.status_code == 201, pa.text
    proj_a_id = pa.json()["id"]

    pb = client.post(
        "/api/projects",
        headers=pm_headers,
        json={
            "project_code": "PRJ-BETA-1",
            "name": "Beta Servo Actuator",
            "customer_id": seeded_test_data["cust_b_id"],
            "facility_id": seeded_test_data["facility_id"],
            "status": "At Risk",
            "priority": "Medium",
            "progress_percentage": 30,
            "stage": "R&D",
        },
    )
    assert pb.status_code == 201, pb.text
    proj_b_id = pb.json()["id"]

    # Customer A only sees Customer A's projects and gets 403 on Customer B
    list_a = client.get("/api/projects", headers=cust_a_headers)
    assert list_a.status_code == 200
    codes_a = [p["project_code"] for p in list_a.json()["items"]]
    assert "PRJ-ALPHA-1" in codes_a
    assert "PRJ-BETA-1" not in codes_a

    forbidden_b = client.get(f"/api/projects/{proj_b_id}", headers=cust_a_headers)
    assert forbidden_b.status_code == 403

    # Customer B cannot access internal quality or user management
    assert client.get("/api/quality/ncr", headers=cust_b_headers).status_code == 403
    assert client.get("/api/users", headers=cust_b_headers).status_code == 403

    # Production Operator cannot create projects or manage users
    assert client.post(
        "/api/projects",
        headers=op_headers,
        json={"project_code": "PRJ-UNAUTH", "name": "Unauth", "customer_id": seeded_test_data["cust_a_id"]},
    ).status_code == 403

    # Input validation check: invalid status rejected (422)
    invalid = client.post(
        "/api/projects",
        headers=pm_headers,
        json={
            "project_code": "PRJ-BAD",
            "name": "Bad Status",
            "customer_id": seeded_test_data["cust_a_id"],
            "status": "UnknownStatus",
        },
    )
    assert invalid.status_code == 422

    # Save proj_a_id on client for subsequent workflow checks if needed
    assert proj_a_id > 0


def test_workflow1_project_to_production_and_shipment(client, seeded_test_data):
    pm_headers = auth_headers(client, "test_pm")
    prod_headers = auth_headers(client, "test_prod")
    op_headers = auth_headers(client, "test_op")
    log_headers = auth_headers(client, "test_log")
    cust_a_headers = auth_headers(client, "cust_a_user")

    proj_list = client.get("/api/projects", headers=pm_headers, params={"search": "PRJ-ALPHA-1"}).json()["items"]
    proj_id = proj_list[0]["id"]

    # 1. Milestone
    ms = client.post(
        "/api/milestones",
        headers=pm_headers,
        json={
            "project_id": proj_id,
            "title": "Pilot Run Validation",
            "planned_date": str(date.today() + timedelta(days=5)),
            "status": "In Progress",
        },
    )
    assert ms.status_code == 201

    # 2. Work Order
    wo = client.post(
        "/api/work-orders",
        headers=prod_headers,
        json={
            "work_order_number": "WO-WF1-100",
            "project_id": proj_id,
            "facility_id": seeded_test_data["facility_id"],
            "production_line_id": seeded_test_data["line_id"],
            "product_name": "Alpha Power Inverter",
            "target_quantity": 100,
            "stage": "Assembly",
            "status": "In Progress",
            "cycle_time_minutes": 14.5,
        },
    )
    assert wo.status_code == 201
    wo_id = wo.json()["id"]

    # 3. Production Record (triggers deviation notification because 70/100 = 70% < 80%)
    rec = client.post(
        "/api/production",
        headers=op_headers,
        json={
            "project_id": proj_id,
            "work_order_id": wo_id,
            "facility_id": seeded_test_data["facility_id"],
            "production_line_id": seeded_test_data["line_id"],
            "shift": "Shift A",
            "production_date": str(date.today()),
            "planned_quantity": 100,
            "actual_quantity": 70,
            "wip_quantity": 15,
            "defective_quantity": 7,
            "rework_quantity": 2,
        },
    )
    assert rec.status_code == 201
    body = rec.json()
    assert body["good_units"] == 63
    assert body["achievement_pct"] == 70.0
    assert body["defect_rate_pct"] == 10.0
    assert body["yield_pct"] == 90.0

    # 4. Shipment
    shp = client.post(
        "/api/shipments",
        headers=log_headers,
        json={
            "shipment_number": "SHP-WF1-01",
            "project_id": proj_id,
            "work_order_id": wo_id,
            "carrier": "DHL Express",
            "tracking_number": "TRK-WF1-999",
            "origin": "Austin",
            "destination": "San Jose",
            "dispatch_date": str(date.today()),
            "expected_delivery_date": str(date.today() + timedelta(days=3)),
            "status": "In Transit",
        },
    )
    assert shp.status_code == 201

    # Customer A sees shipment
    cust_ships = client.get("/api/shipments", headers=cust_a_headers)
    assert cust_ships.status_code == 200
    assert any(s["shipment_number"] == "SHP-WF1-01" for s in cust_ships.json()["items"])


def test_workflow2_quality_defect_ncr_capa(client):
    qa_headers = auth_headers(client, "test_qa")
    pm_headers = auth_headers(client, "test_pm")
    wo = client.get("/api/work-orders", headers=pm_headers).json()["items"][0]

    # 1. Inspection failure
    insp = client.post(
        "/api/quality/inspections",
        headers=qa_headers,
        json={
            "project_id": wo["project_id"],
            "work_order_id": wo["id"],
            "inspection_type": "In-Line",
            "station": "AOI-1",
            "inspected_quantity": 50,
            "passed_quantity": 45,
            "failed_quantity": 5,
            "result": "Fail",
            "inspection_date": str(date.today()),
        },
    )
    assert insp.status_code == 201

    # 2. Defect
    defect = client.post(
        "/api/quality/defects",
        headers=qa_headers,
        json={
            "project_id": wo["project_id"],
            "work_order_id": wo["id"],
            "inspection_id": insp.json()["id"],
            "category": "Solder Bridge",
            "description": "Bridge on U14 pin 3-4",
            "severity": "Critical",
            "station": "AOI-1",
            "date_reported": str(date.today()),
            "quantity_affected": 5,
        },
    )
    assert defect.status_code == 201

    # 3. NCR
    ncr = client.post(
        "/api/quality/ncr",
        headers=qa_headers,
        json={
            "project_id": wo["project_id"],
            "work_order_id": wo["id"],
            "defect_id": defect.json()["id"],
            "title": "Critical Solder Bridge Lot",
            "defect_details": "5 boards failed AOI",
            "affected_product": wo["product_name"],
            "affected_quantity": 5,
            "containment_actions": "Lot quarantined",
            "severity": "Critical",
        },
    )
    assert ncr.status_code == 201
    ncr_id = ncr.json()["id"]

    # 4. CAPA & Verify -> auto-closes NCR
    capa = client.post(
        "/api/quality/capa",
        headers=qa_headers,
        json={
            "ncr_id": ncr_id,
            "project_id": wo["project_id"],
            "title": "Stencil Clean Automation",
            "root_cause_analysis": "Paste smear",
            "five_why_analysis": "5-Why complete",
            "corrective_actions": "Replaced stencil",
            "preventive_actions": "Auto lockout",
            "due_date": str(date.today() + timedelta(days=7)),
        },
    )
    assert capa.status_code == 201
    capa_id = capa.json()["id"]

    verified = client.put(
        f"/api/quality/capa/{capa_id}",
        headers=qa_headers,
        json={"verification_status": "Verified", "status": "Closed"},
    )
    assert verified.status_code == 200

    ncrs = client.get("/api/quality/ncr", headers=qa_headers).json()["items"]
    closed_ncr = next(n for n in ncrs if n["id"] == ncr_id)
    assert closed_ncr["status"] == "Closed"


def test_workflow3_supply_chain_and_inventory(client, seeded_test_data):
    scm_headers = auth_headers(client, "test_scm")

    sup = client.post(
        "/api/suppliers",
        headers=scm_headers,
        json={"supplier_code": "SUP-TST-1", "name": "Silicon Works", "lead_time_days": 10},
    )
    assert sup.status_code == 201
    sup_id = sup.json()["id"]

    inv = client.post(
        "/api/inventory",
        headers=scm_headers,
        json={
            "sku": "SKU-TST-100",
            "name": "SiC MOSFET Die",
            "facility_id": seeded_test_data["facility_id"],
            "supplier_id": sup_id,
            "total_stock": 100,
            "allocated_stock": 20,
            "minimum_stock": 50,
            "unit_cost": 12.5,
        },
    )
    assert inv.status_code == 201
    inv_id = inv.json()["id"]
    assert inv.json()["available_stock"] == 80.0
    assert inv.json()["low_stock_alert"] is False

    # Create PO & Receive -> total_stock increases by 50 -> 150
    po = client.post(
        "/api/purchase-orders",
        headers=scm_headers,
        json={
            "supplier_id": sup_id,
            "order_date": str(date.today()),
            "status": "Pending",
            "items": [
                {
                    "inventory_item_id": inv_id,
                    "material_name": "SiC MOSFET Die",
                    "sku": "SKU-TST-100",
                    "quantity": 50,
                    "unit_price": 12.5,
                }
            ],
        },
    )
    assert po.status_code == 201
    po_id = po.json()["id"]
    po_item_id = po.json()["items"][0]["id"]

    assert client.put(f"/api/purchase-orders/{po_id}", headers=scm_headers, json={"status": "Approved"}).status_code == 200
    rec = client.post(
        f"/api/purchase-orders/{po_id}/receive",
        headers=scm_headers,
        json={"items": [{"item_id": po_item_id, "received_quantity": 50}]},
    )
    assert rec.status_code == 200
    assert rec.json()["status"] == "Completed"

    # Stock out 90 -> total 60, allocated 20 -> available 40 <= min 50 -> low stock alert True
    tx = client.post(
        "/api/inventory/transactions",
        headers=scm_headers,
        json={"inventory_item_id": inv_id, "transaction_type": "Stock Out", "quantity": 90, "notes": "Line consumption"},
    )
    assert tx.status_code == 201
    assert tx.json()["new_stock"] == 60.0

    low_list = client.get("/api/inventory", headers=scm_headers, params={"low_stock_only": True}).json()["items"]
    assert any(i["id"] == inv_id and i["low_stock_alert"] is True for i in low_list)


def test_workflow4_after_sales_rma_repair_warranty(client):
    cust_a_headers = auth_headers(client, "cust_a_user")
    svc_headers = auth_headers(client, "test_svc")

    rma = client.post(
        "/api/rma",
        headers=cust_a_headers,
        json={
            "product_name": "Alpha Power Inverter",
            "serial_number": "SN-ALPHA-001",
            "issue_reason": "Over-temperature trip",
            "issue_description": "Tripped after 15 mins at 80kW load.",
        },
    )
    assert rma.status_code == 201
    rma_id = rma.json()["id"]

    # Service approves RMA
    upd = client.put(f"/api/rma/{rma_id}", headers=svc_headers, json={"status": "Approved"})
    assert upd.status_code == 200

    # Repair case created and quoted; customer approves quote
    rep = client.post(
        "/api/repairs",
        headers=svc_headers,
        json={
            "rma_id": rma_id,
            "product_name": "Alpha Power Inverter",
            "serial_number": "SN-ALPHA-001",
            "diagnosis": "Thermal pad void",
            "quotation_amount": 420.0,
            "status": "Quoted",
        },
    )
    assert rep.status_code == 201
    rep_id = rep.json()["id"]

    cust_approve = client.put(
        f"/api/repairs/{rep_id}",
        headers=cust_a_headers,
        json={"customer_approval_status": "Approved"},
    )
    assert cust_approve.status_code == 200
    assert cust_approve.json()["customer_approval_status"] == "Approved"

    # Warranty claim
    claim = client.post(
        "/api/warranty",
        headers=cust_a_headers,
        json={
            "product_name": "Alpha Power Inverter",
            "serial_number": "SN-ALPHA-001",
            "warranty_start_date": str(date.today() - timedelta(days=90)),
            "warranty_end_date": str(date.today() + timedelta(days=270)),
            "claim_date": str(date.today()),
            "issue_description": "Covered module failure",
            "claim_amount": 420.0,
        },
    )
    assert claim.status_code == 201
    assert claim.json()["is_within_warranty"] is True


def test_documents_upload_approval_analytics_and_notifications(client):
    eng_headers = auth_headers(client, "test_eng")
    qa_headers = auth_headers(client, "test_qa")
    cust_a_headers = auth_headers(client, "cust_a_user")
    pm_headers = auth_headers(client, "test_pm")

    proj_a_id = client.get("/api/projects", headers=pm_headers, params={"search": "PRJ-ALPHA-1"}).json()["items"][0]["id"]

    # Upload BOM doc as Pending Approval
    up = client.post(
        "/api/documents/upload",
        headers=eng_headers,
        data={
            "title": "Alpha BOM Rev A",
            "category": "BOM",
            "project_id": str(proj_a_id),
            "version_number": "1.0",
            "eco_number": "ECO-100",
            "status_value": "Pending Approval",
        },
        files={"file": ("alpha_bom.txt", b"item,qty\nIGBT,6\n", "text/plain")},
    )
    assert up.status_code == 201, up.text
    doc_id = up.json()["id"]

    # Customer cannot view/download before approval
    assert client.get(f"/api/documents/{doc_id}/download", headers=cust_a_headers).status_code == 403

    # QA approves document -> Customer can now view and download
    app_res = client.post(
        f"/api/documents/{doc_id}/approve",
        headers=qa_headers,
        json={"decision": "Approved", "comments": "Looks good"},
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "Approved"

    dl = client.get(f"/api/documents/{doc_id}/download", headers=cust_a_headers)
    assert dl.status_code == 200
    assert b"IGBT,6" in dl.content

    # Analytics & CSV/XLSX export
    exec_res = client.get("/api/analytics/executive", headers=pm_headers)
    assert exec_res.status_code == 200
    assert exec_res.json()["total_projects"] >= 2

    csv_res = client.get("/api/analytics/export", headers=pm_headers, params={"report_type": "projects", "format": "csv"})
    assert csv_res.status_code == 200
    assert "PRJ-ALPHA-1" in csv_res.text

    xlsx_res = client.get("/api/analytics/export", headers=pm_headers, params={"report_type": "production", "format": "xlsx"})
    assert xlsx_res.status_code == 200
    assert len(xlsx_res.content) > 100

    # Notifications exist and can be marked read
    notifs = client.get("/api/notifications", headers=qa_headers)
    assert notifs.status_code == 200
    assert len(notifs.json()["items"]) > 0
    nid = notifs.json()["items"][0]["id"]
    assert client.put(f"/api/notifications/{nid}/read", headers=qa_headers).status_code == 200
