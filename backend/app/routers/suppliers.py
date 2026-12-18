from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.permissions import (
    INTERNAL_ROLES,
    ROLE_SUPPLY_CHAIN_MANAGER,
    ROLE_SUPER_ADMIN,
    require_roles,
)
from app.models.supplier import Supplier
from app.models.user import User
from app.schemas.inventory import SupplierCreate, SupplierOut, SupplierUpdate
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api/suppliers", tags=["Suppliers"])


@router.get("")
def list_suppliers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    query = db.query(Supplier)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter((Supplier.name.ilike(term)) | (Supplier.supplier_code.ilike(term)) | (Supplier.category.ilike(term)))
    if status_filter:
        query = query.filter(Supplier.status == status_filter)
    query = query.order_by(Supplier.name.asc())
    return paginate_query(query, page, page_size, lambda s: SupplierOut.model_validate(s))


@router.post("", response_model=SupplierOut, status_code=status.HTTP_201_CREATED)
def create_supplier(
    payload: SupplierCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SUPPLY_CHAIN_MANAGER)),
):
    if db.query(Supplier).filter(Supplier.supplier_code == payload.supplier_code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Supplier code already exists.")
    supplier = Supplier(**payload.model_dump())
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return SupplierOut.model_validate(supplier)


@router.put("/{supplier_id}", response_model=SupplierOut)
def update_supplier(
    supplier_id: int,
    payload: SupplierUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SUPPLY_CHAIN_MANAGER)),
):
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(supplier, k, v)
    db.commit()
    db.refresh(supplier)
    return SupplierOut.model_validate(supplier)


@router.delete("/{supplier_id}")
def delete_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SUPPLY_CHAIN_MANAGER)),
):
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found.")
    if supplier.purchase_orders:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete supplier with purchase orders.")
    db.delete(supplier)
    db.commit()
    return {"message": "Supplier deleted successfully."}
