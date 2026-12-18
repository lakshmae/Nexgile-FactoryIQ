from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import ROLE_SUPER_ADMIN, is_customer_user, require_roles
from app.models.customer import Customer, Facility
from app.models.user import User
from app.schemas.user import CustomerCreate, CustomerOut, CustomerUpdate, FacilityCreate, FacilityOut, FacilityUpdate
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api", tags=["Customers & Facilities"])


@router.get("/customers")
def list_customers(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Customer)
    if is_customer_user(current_user):
        query = query.filter(Customer.id == current_user.customer_id)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter((Customer.name.ilike(term)) | (Customer.code.ilike(term)))
    query = query.order_by(Customer.name.asc())
    return paginate_query(query, page, page_size, lambda c: CustomerOut.model_validate(c))


@router.post("/customers", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN)),
):
    if db.query(Customer).filter(Customer.code == payload.code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Customer code already exists.")
    cust = Customer(**payload.model_dump())
    db.add(cust)
    db.commit()
    db.refresh(cust)
    return CustomerOut.model_validate(cust)


@router.put("/customers/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: int,
    payload: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN)),
):
    cust = db.query(Customer).filter(Customer.id == customer_id).first()
    if not cust:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(cust, k, v)
    db.commit()
    db.refresh(cust)
    return CustomerOut.model_validate(cust)


@router.delete("/customers/{customer_id}")
def delete_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN)),
):
    cust = db.query(Customer).filter(Customer.id == customer_id).first()
    if not cust:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")
    if cust.projects:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete customer with active linked projects.",
        )
    db.delete(cust)
    db.commit()
    return {"message": "Customer deleted successfully."}


@router.get("/facilities")
def list_facilities(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Facility)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter((Facility.name.ilike(term)) | (Facility.code.ilike(term)) | (Facility.city.ilike(term)))
    query = query.order_by(Facility.name.asc())
    return paginate_query(query, page, page_size, lambda f: FacilityOut.model_validate(f))


@router.post("/facilities", response_model=FacilityOut, status_code=status.HTTP_201_CREATED)
def create_facility(
    payload: FacilityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN)),
):
    if db.query(Facility).filter(Facility.code == payload.code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Facility code already exists.")
    facility = Facility(**payload.model_dump())
    db.add(facility)
    db.commit()
    db.refresh(facility)
    return FacilityOut.model_validate(facility)


@router.put("/facilities/{facility_id}", response_model=FacilityOut)
def update_facility(
    facility_id: int,
    payload: FacilityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN)),
):
    facility = db.query(Facility).filter(Facility.id == facility_id).first()
    if not facility:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Facility not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(facility, k, v)
    db.commit()
    db.refresh(facility)
    return FacilityOut.model_validate(facility)
