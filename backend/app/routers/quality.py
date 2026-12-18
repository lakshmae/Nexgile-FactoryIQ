from datetime import date, datetime, timedelta, timezone
from typing import Optional
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.permissions import (
    INTERNAL_ROLES,
    ROLE_PRODUCTION_MANAGER,
    ROLE_PRODUCTION_OPERATOR,
    ROLE_QUALITY_ENGINEER,
    ROLE_QUALITY_MANAGER,
    ROLE_SUPER_ADMIN,
    require_roles,
)
from app.models.quality import Audit, CAPARecord, Certification, Defect, Inspection, NCRRecord
from app.models.user import User
from app.schemas.quality import (
    AuditCreate,
    AuditOut,
    AuditUpdate,
    CAPACreate,
    CAPAOut,
    CAPAUpdate,
    CertificationCreate,
    CertificationOut,
    CertificationUpdate,
    DefectCreate,
    DefectOut,
    DefectUpdate,
    InspectionCreate,
    InspectionOut,
    InspectionUpdate,
    NCRCreate,
    NCROut,
    NCRUpdate,
)
from app.services.notification_service import notify_roles
from app.utils.file_upload import save_upload_file
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api/quality", tags=["Quality & Compliance"])


def _gen_code(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:6].upper()}"


@router.get("/dashboard")
def quality_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    inspections = db.query(Inspection).all()
    total_insp = len(inspections)
    passed_insp = sum(1 for i in inspections if i.result == "Pass")
    failed_insp = sum(1 for i in inspections if i.result == "Fail")
    total_inspected_units = sum(i.inspected_quantity for i in inspections)
    total_failed_units = sum(i.failed_quantity for i in inspections)
    defect_rate = round((total_failed_units / total_inspected_units) * 100.0, 2) if total_inspected_units > 0 else 0.0

    open_ncrs = db.query(NCRRecord).filter(NCRRecord.status != "Closed").count()
    open_capas = db.query(CAPARecord).filter(CAPARecord.status != "Closed").count()
    soon = date.today() + timedelta(days=45)
    expiring_certs = (
        db.query(Certification)
        .filter(Certification.expiry_date <= soon)
        .count()
    )
    open_audits = db.query(Audit).filter(Audit.status != "Closed").count()
    total_defects = db.query(Defect).count()

    return {
        "total_inspections": total_insp,
        "passed_inspections": passed_insp,
        "failed_inspections": failed_insp,
        "defect_rate_pct": defect_rate,
        "total_defects": total_defects,
        "open_ncrs": open_ncrs,
        "open_capas": open_capas,
        "expiring_certifications": expiring_certs,
        "open_audits": open_audits,
    }


# --- INSPECTIONS ---
def _serialize_inspection(i: Inspection) -> InspectionOut:
    return InspectionOut(
        id=i.id,
        inspection_number=i.inspection_number,
        project_id=i.project_id,
        work_order_id=i.work_order_id,
        production_line_id=i.production_line_id,
        inspection_type=i.inspection_type,
        station=i.station,
        inspected_quantity=i.inspected_quantity,
        passed_quantity=i.passed_quantity,
        failed_quantity=i.failed_quantity,
        result=i.result,
        inspector_id=i.inspector_id,
        evidence_file_path=i.evidence_file_path,
        notes=i.notes,
        inspection_date=i.inspection_date,
        created_at=i.created_at,
        updated_at=i.updated_at,
        project_name=i.project.name if i.project else None,
        work_order_number=i.work_order.work_order_number if i.work_order else None,
        inspector_name=i.inspector.full_name if i.inspector else None,
    )


@router.get("/inspections")
def list_inspections(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    project_id: Optional[int] = None,
    result: Optional[str] = None,
    inspection_type: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    query = db.query(Inspection).options(
        joinedload(Inspection.project), joinedload(Inspection.work_order), joinedload(Inspection.inspector)
    )
    if project_id is not None:
        query = query.filter(Inspection.project_id == project_id)
    if result:
        query = query.filter(Inspection.result == result)
    if inspection_type:
        query = query.filter(Inspection.inspection_type == inspection_type)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter((Inspection.inspection_number.ilike(term)) | (Inspection.station.ilike(term)))
    query = query.order_by(Inspection.inspection_date.desc(), Inspection.id.desc())
    return paginate_query(query, page, page_size, _serialize_inspection)


@router.post("/inspections", response_model=InspectionOut, status_code=status.HTTP_201_CREATED)
def create_inspection(
    payload: InspectionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(
            ROLE_SUPER_ADMIN,
            ROLE_QUALITY_MANAGER,
            ROLE_QUALITY_ENGINEER,
            ROLE_PRODUCTION_MANAGER,
            ROLE_PRODUCTION_OPERATOR,
        )
    ),
):
    data = payload.model_dump()
    if not data.get("inspection_number"):
        data["inspection_number"] = _gen_code("INSP")
    if data.get("inspector_id") is None:
        data["inspector_id"] = current_user.id
    insp = Inspection(**data)
    db.add(insp)
    db.commit()
    insp = (
        db.query(Inspection)
        .options(joinedload(Inspection.project), joinedload(Inspection.work_order), joinedload(Inspection.inspector))
        .filter(Inspection.id == insp.id)
        .first()
    )
    if insp.result == "Fail":
        notify_roles(
            db,
            ["Quality Manager", "Quality Engineer", "Production Manager"],
            title=f"Inspection Failed: {insp.inspection_number}",
            message=f"{insp.inspection_type} inspection failed ({insp.failed_quantity} units) at station {insp.station or 'N/A'}.",
            category="quality_inspection",
            severity="critical",
            related_entity_type="inspection",
            related_entity_id=insp.id,
            link_path="/quality",
        )
    return _serialize_inspection(insp)


@router.put("/inspections/{inspection_id}", response_model=InspectionOut)
def update_inspection(
    inspection_id: int,
    payload: InspectionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(ROLE_SUPER_ADMIN, ROLE_QUALITY_MANAGER, ROLE_QUALITY_ENGINEER)
    ),
):
    insp = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not insp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inspection not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(insp, k, v)
    db.commit()
    insp = (
        db.query(Inspection)
        .options(joinedload(Inspection.project), joinedload(Inspection.work_order), joinedload(Inspection.inspector))
        .filter(Inspection.id == inspection_id)
        .first()
    )
    return _serialize_inspection(insp)


@router.post("/inspections/{inspection_id}/evidence")
async def upload_inspection_evidence(
    inspection_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(ROLE_SUPER_ADMIN, ROLE_QUALITY_MANAGER, ROLE_QUALITY_ENGINEER)
    ),
):
    insp = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not insp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inspection not found.")
    saved = await save_upload_file(file, subfolder="quality")
    insp.evidence_file_path = saved["file_path"]
    db.commit()
    return {"evidence_file_path": insp.evidence_file_path}


# --- DEFECTS ---
def _serialize_defect(d: Defect) -> DefectOut:
    return DefectOut(
        id=d.id,
        defect_code=d.defect_code,
        project_id=d.project_id,
        work_order_id=d.work_order_id,
        inspection_id=d.inspection_id,
        category=d.category,
        description=d.description,
        severity=d.severity,
        station=d.station,
        date_reported=d.date_reported,
        assigned_engineer_id=d.assigned_engineer_id,
        resolution_status=d.resolution_status,
        quantity_affected=d.quantity_affected,
        created_at=d.created_at,
        updated_at=d.updated_at,
        work_order_number=d.work_order.work_order_number if d.work_order else None,
        assigned_engineer_name=d.assigned_engineer.full_name if d.assigned_engineer else None,
    )


@router.get("/defects")
def list_defects(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    severity: Optional[str] = None,
    resolution_status: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    query = db.query(Defect).options(joinedload(Defect.work_order), joinedload(Defect.assigned_engineer))
    if category:
        query = query.filter(Defect.category == category)
    if severity:
        query = query.filter(Defect.severity == severity)
    if resolution_status:
        query = query.filter(Defect.resolution_status == resolution_status)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter((Defect.defect_code.ilike(term)) | (Defect.description.ilike(term)))
    query = query.order_by(Defect.date_reported.desc(), Defect.id.desc())
    return paginate_query(query, page, page_size, _serialize_defect)


@router.post("/defects", response_model=DefectOut, status_code=status.HTTP_201_CREATED)
def create_defect(
    payload: DefectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(
            ROLE_SUPER_ADMIN,
            ROLE_QUALITY_MANAGER,
            ROLE_QUALITY_ENGINEER,
            ROLE_PRODUCTION_MANAGER,
            ROLE_PRODUCTION_OPERATOR,
        )
    ),
):
    data = payload.model_dump()
    if not data.get("defect_code"):
        data["defect_code"] = _gen_code("DEF")
    defect = Defect(**data)
    db.add(defect)
    db.commit()
    defect = (
        db.query(Defect)
        .options(joinedload(Defect.work_order), joinedload(Defect.assigned_engineer))
        .filter(Defect.id == defect.id)
        .first()
    )
    return _serialize_defect(defect)


@router.put("/defects/{defect_id}", response_model=DefectOut)
def update_defect(
    defect_id: int,
    payload: DefectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_QUALITY_MANAGER, ROLE_QUALITY_ENGINEER)),
):
    defect = db.query(Defect).filter(Defect.id == defect_id).first()
    if not defect:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Defect not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(defect, k, v)
    db.commit()
    defect = (
        db.query(Defect)
        .options(joinedload(Defect.work_order), joinedload(Defect.assigned_engineer))
        .filter(Defect.id == defect_id)
        .first()
    )
    return _serialize_defect(defect)


# --- NCR ---
def _serialize_ncr(n: NCRRecord) -> NCROut:
    return NCROut(
        id=n.id,
        ncr_number=n.ncr_number,
        project_id=n.project_id,
        work_order_id=n.work_order_id,
        defect_id=n.defect_id,
        title=n.title,
        defect_details=n.defect_details,
        affected_product=n.affected_product,
        affected_quantity=n.affected_quantity,
        containment_actions=n.containment_actions,
        photo_path=n.photo_path,
        responsible_user_id=n.responsible_user_id,
        status=n.status,
        severity=n.severity,
        closed_at=n.closed_at,
        created_at=n.created_at,
        updated_at=n.updated_at,
        responsible_user_name=n.responsible_user.full_name if n.responsible_user else None,
    )


@router.get("/ncr")
def list_ncr(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    query = db.query(NCRRecord).options(joinedload(NCRRecord.responsible_user))
    if status_filter:
        query = query.filter(NCRRecord.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter((NCRRecord.ncr_number.ilike(term)) | (NCRRecord.title.ilike(term)))
    query = query.order_by(NCRRecord.id.desc())
    return paginate_query(query, page, page_size, _serialize_ncr)


@router.post("/ncr", response_model=NCROut, status_code=status.HTTP_201_CREATED)
def create_ncr(
    payload: NCRCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_QUALITY_MANAGER, ROLE_QUALITY_ENGINEER)),
):
    data = payload.model_dump()
    if not data.get("ncr_number"):
        data["ncr_number"] = _gen_code("NCR")
    ncr = NCRRecord(**data)
    db.add(ncr)
    db.commit()
    ncr = (
        db.query(NCRRecord)
        .options(joinedload(NCRRecord.responsible_user))
        .filter(NCRRecord.id == ncr.id)
        .first()
    )
    notify_roles(
        db,
        ["Quality Manager", "Quality Engineer", "Production Manager"],
        title=f"New NCR Created: {ncr.ncr_number}",
        message=f"NCR '{ncr.title}' opened ({ncr.severity}, qty: {ncr.affected_quantity}).",
        category="ncr",
        severity="critical",
        related_entity_type="ncr",
        related_entity_id=ncr.id,
        link_path="/quality",
    )
    return _serialize_ncr(ncr)


@router.put("/ncr/{ncr_id}", response_model=NCROut)
def update_ncr(
    ncr_id: int,
    payload: NCRUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_QUALITY_MANAGER, ROLE_QUALITY_ENGINEER)),
):
    ncr = db.query(NCRRecord).filter(NCRRecord.id == ncr_id).first()
    if not ncr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="NCR not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(ncr, k, v)
    if payload.status == "Closed" and ncr.closed_at is None:
        ncr.closed_at = datetime.now(timezone.utc)
    db.commit()
    ncr = (
        db.query(NCRRecord)
        .options(joinedload(NCRRecord.responsible_user))
        .filter(NCRRecord.id == ncr_id)
        .first()
    )
    return _serialize_ncr(ncr)


@router.post("/ncr/{ncr_id}/photo")
async def upload_ncr_photo(
    ncr_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_QUALITY_MANAGER, ROLE_QUALITY_ENGINEER)),
):
    ncr = db.query(NCRRecord).filter(NCRRecord.id == ncr_id).first()
    if not ncr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="NCR not found.")
    saved = await save_upload_file(file, subfolder="ncr")
    ncr.photo_path = saved["file_path"]
    db.commit()
    return {"photo_path": ncr.photo_path}


# --- CAPA ---
def _serialize_capa(c: CAPARecord) -> CAPAOut:
    return CAPAOut(
        id=c.id,
        capa_number=c.capa_number,
        ncr_id=c.ncr_id,
        project_id=c.project_id,
        title=c.title,
        root_cause_analysis=c.root_cause_analysis,
        five_why_analysis=c.five_why_analysis,
        fishbone_analysis=c.fishbone_analysis,
        corrective_actions=c.corrective_actions,
        preventive_actions=c.preventive_actions,
        owner_id=c.owner_id,
        due_date=c.due_date,
        verification_status=c.verification_status,
        effectiveness_notes=c.effectiveness_notes,
        status=c.status,
        created_at=c.created_at,
        updated_at=c.updated_at,
        owner_name=c.owner.full_name if c.owner else None,
    )


@router.get("/capa")
def list_capa(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    query = db.query(CAPARecord).options(joinedload(CAPARecord.owner))
    if status_filter:
        query = query.filter(CAPARecord.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter((CAPARecord.capa_number.ilike(term)) | (CAPARecord.title.ilike(term)))
    query = query.order_by(CAPARecord.id.desc())
    return paginate_query(query, page, page_size, _serialize_capa)


@router.post("/capa", response_model=CAPAOut, status_code=status.HTTP_201_CREATED)
def create_capa(
    payload: CAPACreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_QUALITY_MANAGER, ROLE_QUALITY_ENGINEER)),
):
    data = payload.model_dump()
    if not data.get("capa_number"):
        data["capa_number"] = _gen_code("CAPA")
    capa = CAPARecord(**data)
    db.add(capa)
    if capa.ncr_id:
        ncr = db.query(NCRRecord).filter(NCRRecord.id == capa.ncr_id).first()
        if ncr and ncr.status != "Closed":
            ncr.status = "CAPA Initiated"
    db.commit()
    capa = db.query(CAPARecord).options(joinedload(CAPARecord.owner)).filter(CAPARecord.id == capa.id).first()
    notify_roles(
        db,
        ["Quality Manager", "Engineering Manager"],
        title=f"CAPA Action Initiated: {capa.capa_number}",
        message=f"CAPA '{capa.title}' assigned; due {capa.due_date or 'TBD'}.",
        category="capa",
        severity="warning",
        related_entity_type="capa",
        related_entity_id=capa.id,
        link_path="/quality",
    )
    return _serialize_capa(capa)


@router.put("/capa/{capa_id}", response_model=CAPAOut)
def update_capa(
    capa_id: int,
    payload: CAPAUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_QUALITY_MANAGER, ROLE_QUALITY_ENGINEER)),
):
    capa = db.query(CAPARecord).filter(CAPARecord.id == capa_id).first()
    if not capa:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CAPA not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(capa, k, v)
    if capa.verification_status == "Verified" and capa.status == "Closed" and capa.ncr_id:
        ncr = db.query(NCRRecord).filter(NCRRecord.id == capa.ncr_id).first()
        if ncr:
            ncr.status = "Closed"
            ncr.closed_at = datetime.now(timezone.utc)
    db.commit()
    capa = db.query(CAPARecord).options(joinedload(CAPARecord.owner)).filter(CAPARecord.id == capa_id).first()
    return _serialize_capa(capa)


# --- CERTIFICATIONS ---
def _serialize_cert(c: Certification) -> CertificationOut:
    return CertificationOut(
        id=c.id,
        name=c.name,
        certification_number=c.certification_number,
        category=c.category,
        issuing_organization=c.issuing_organization,
        facility_id=c.facility_id,
        issue_date=c.issue_date,
        expiry_date=c.expiry_date,
        renewal_status=c.renewal_status,
        certificate_file_path=c.certificate_file_path,
        created_at=c.created_at,
        updated_at=c.updated_at,
        facility_name=c.facility.name if c.facility else None,
    )


@router.get("/certifications")
def list_certifications(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    renewal_status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    query = db.query(Certification).options(joinedload(Certification.facility))
    if category:
        query = query.filter(Certification.category == category)
    if renewal_status:
        query = query.filter(Certification.renewal_status == renewal_status)
    query = query.order_by(Certification.expiry_date.asc())
    return paginate_query(query, page, page_size, _serialize_cert)


@router.post("/certifications", response_model=CertificationOut, status_code=status.HTTP_201_CREATED)
def create_certification(
    payload: CertificationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_QUALITY_MANAGER, ROLE_QUALITY_ENGINEER)),
):
    if db.query(Certification).filter(Certification.certification_number == payload.certification_number).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Certification number already exists.")
    cert = Certification(**payload.model_dump())
    db.add(cert)
    db.commit()
    cert = (
        db.query(Certification)
        .options(joinedload(Certification.facility))
        .filter(Certification.id == cert.id)
        .first()
    )
    if cert.expiry_date <= date.today() + timedelta(days=45):
        notify_roles(
            db,
            ["Quality Manager", "Super Admin"],
            title=f"Certification Expiring: {cert.name}",
            message=f"Certification {cert.certification_number} expires on {cert.expiry_date}.",
            category="certification_expiry",
            severity="warning",
            related_entity_type="certification",
            related_entity_id=cert.id,
            link_path="/quality",
        )
    return _serialize_cert(cert)


@router.put("/certifications/{cert_id}", response_model=CertificationOut)
def update_certification(
    cert_id: int,
    payload: CertificationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_QUALITY_MANAGER, ROLE_QUALITY_ENGINEER)),
):
    cert = db.query(Certification).filter(Certification.id == cert_id).first()
    if not cert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certification not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(cert, k, v)
    db.commit()
    cert = db.query(Certification).options(joinedload(Certification.facility)).filter(Certification.id == cert_id).first()
    return _serialize_cert(cert)


# --- AUDITS ---
def _serialize_audit(a: Audit) -> AuditOut:
    return AuditOut(
        id=a.id,
        audit_number=a.audit_number,
        title=a.title,
        audit_type=a.audit_type,
        facility_id=a.facility_id,
        project_id=a.project_id,
        auditor_id=a.auditor_id,
        scheduled_date=a.scheduled_date,
        completed_date=a.completed_date,
        checklist_summary=a.checklist_summary,
        findings=a.findings,
        corrective_actions=a.corrective_actions,
        status=a.status,
        score=a.score,
        created_at=a.created_at,
        updated_at=a.updated_at,
        facility_name=a.facility.name if a.facility else None,
        auditor_name=a.auditor.full_name if a.auditor else None,
    )


@router.get("/audits")
def list_audits(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    query = db.query(Audit).options(joinedload(Audit.facility), joinedload(Audit.auditor))
    if status_filter:
        query = query.filter(Audit.status == status_filter)
    query = query.order_by(Audit.scheduled_date.desc())
    return paginate_query(query, page, page_size, _serialize_audit)


@router.post("/audits", response_model=AuditOut, status_code=status.HTTP_201_CREATED)
def create_audit(
    payload: AuditCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_QUALITY_MANAGER, ROLE_QUALITY_ENGINEER)),
):
    data = payload.model_dump()
    if not data.get("audit_number"):
        data["audit_number"] = _gen_code("AUD")
    audit = Audit(**data)
    db.add(audit)
    db.commit()
    audit = (
        db.query(Audit)
        .options(joinedload(Audit.facility), joinedload(Audit.auditor))
        .filter(Audit.id == audit.id)
        .first()
    )
    return _serialize_audit(audit)


@router.put("/audits/{audit_id}", response_model=AuditOut)
def update_audit(
    audit_id: int,
    payload: AuditUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_QUALITY_MANAGER, ROLE_QUALITY_ENGINEER)),
):
    audit = db.query(Audit).filter(Audit.id == audit_id).first()
    if not audit:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(audit, k, v)
    db.commit()
    audit = (
        db.query(Audit)
        .options(joinedload(Audit.facility), joinedload(Audit.auditor))
        .filter(Audit.id == audit_id)
        .first()
    )
    return _serialize_audit(audit)
