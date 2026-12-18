import logging
import os
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import is_customer_user
from app.init_db import init_db
from app.models.document import Document
from app.models.inventory import InventoryItem
from app.models.production import WorkOrder
from app.models.project import Project
from app.models.shipment import Shipment
from app.models.user import User
from app.routers import (
    analytics,
    auth,
    customers,
    documents,
    inventory,
    knowledge,
    milestones,
    notifications,
    production,
    projects,
    purchase_orders,
    quality,
    repairs,
    rma,
    shipments,
    suppliers,
    users,
    warranty,
    work_orders,
)

settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("factoryiq")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    if os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"):
        from app.seed import seed_database
        seed_database()
    logger.info("Nexgile-FactoryIQ API started in %s mode.", settings.APP_ENV)
    yield
    logger.info("Nexgile-FactoryIQ API shutting down.")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Centralized Manufacturing Management Portal connecting customers and internal engineering, production, quality, supply chain, logistics, and service teams.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": True, "detail": exc.detail, "status_code": exc.status_code},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": True,
            "detail": "Validation failed",
            "errors": exc.errors(),
            "status_code": 422,
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": True, "detail": "An internal server error occurred.", "status_code": 500},
    )


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(customers.router)
app.include_router(projects.router)
app.include_router(milestones.router)
app.include_router(work_orders.router)
app.include_router(production.router)
app.include_router(quality.router)
app.include_router(suppliers.router)
app.include_router(purchase_orders.router)
app.include_router(inventory.router)
app.include_router(shipments.router)
app.include_router(rma.router)
app.include_router(repairs.router)
app.include_router(warranty.router)
app.include_router(documents.router)
app.include_router(knowledge.router)
app.include_router(notifications.router)
app.include_router(analytics.router)


@app.get("/api/health", tags=["System"])
def health_check():
    return {"status": "ok", "app": settings.APP_NAME}


@app.get("/api/search", tags=["System"])
def global_search(
    q: str = Query(..., min_length=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    term = f"%{q.strip()}%"
    results = []

    proj_q = db.query(Project).filter((Project.name.ilike(term)) | (Project.project_code.ilike(term)))
    if is_customer_user(current_user):
        proj_q = proj_q.filter(Project.customer_id == current_user.customer_id)
    for p in proj_q.limit(5).all():
        results.append({"type": "Project", "id": p.id, "title": f"{p.project_code} - {p.name}", "path": f"/projects/{p.id}"})

    wo_q = db.query(WorkOrder).join(Project).filter((WorkOrder.work_order_number.ilike(term)) | (WorkOrder.product_name.ilike(term)))
    if is_customer_user(current_user):
        wo_q = wo_q.filter(Project.customer_id == current_user.customer_id)
    for w in wo_q.limit(5).all():
        results.append({"type": "Work Order", "id": w.id, "title": f"{w.work_order_number} - {w.product_name}", "path": "/production"})

    ship_q = db.query(Shipment).filter((Shipment.shipment_number.ilike(term)) | (Shipment.tracking_number.ilike(term)))
    if is_customer_user(current_user):
        ship_q = ship_q.filter(Shipment.customer_id == current_user.customer_id)
    for s in ship_q.limit(5).all():
        results.append({"type": "Shipment", "id": s.id, "title": f"{s.shipment_number} ({s.carrier})", "path": "/logistics"})

    doc_q = db.query(Document).outerjoin(Project).filter((Document.title.ilike(term)) | (Document.document_code.ilike(term)))
    if is_customer_user(current_user):
        doc_q = doc_q.filter(Project.customer_id == current_user.customer_id, Document.status == "Approved")
    for d in doc_q.limit(5).all():
        results.append({"type": "Document", "id": d.id, "title": f"{d.document_code} - {d.title}", "path": f"/documents/{d.id}"})

    if not is_customer_user(current_user):
        for i in db.query(InventoryItem).filter((InventoryItem.name.ilike(term)) | (InventoryItem.sku.ilike(term))).limit(5).all():
            results.append({"type": "Inventory", "id": i.id, "title": f"{i.sku} - {i.name}", "path": "/inventory"})

    return {"results": results}
