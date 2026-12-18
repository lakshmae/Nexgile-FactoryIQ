from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class ProjectBase(BaseModel):
    project_code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=180)
    customer_id: int
    description: Optional[str] = None
    project_manager_id: Optional[int] = None
    facility_id: Optional[int] = None
    start_date: Optional[date] = None
    expected_end_date: Optional[date] = None
    actual_end_date: Optional[date] = None
    status: str = Field("On Track", pattern="^(On Track|At Risk|Delayed|Completed)$")
    priority: str = Field("Medium", pattern="^(Low|Medium|High|Critical)$")
    progress_percentage: float = Field(0.0, ge=0.0, le=100.0)
    stage: str = "R&D"
    history_notes: Optional[str] = None


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=180)
    customer_id: Optional[int] = None
    description: Optional[str] = None
    project_manager_id: Optional[int] = None
    facility_id: Optional[int] = None
    start_date: Optional[date] = None
    expected_end_date: Optional[date] = None
    actual_end_date: Optional[date] = None
    status: Optional[str] = Field(None, pattern="^(On Track|At Risk|Delayed|Completed)$")
    priority: Optional[str] = Field(None, pattern="^(Low|Medium|High|Critical)$")
    progress_percentage: Optional[float] = Field(None, ge=0.0, le=100.0)
    stage: Optional[str] = None
    history_notes: Optional[str] = None


class ProjectOut(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
    customer_name: Optional[str] = None
    project_manager_name: Optional[str] = None
    facility_name: Optional[str] = None


class ProjectMemberCreate(BaseModel):
    user_id: int
    project_role: str = "Contributor"


class ProjectMemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    user_id: int
    project_role: str
    assigned_at: datetime
    user_name: Optional[str] = None
    user_role: Optional[str] = None


class MilestoneBase(BaseModel):
    project_id: int
    title: str = Field(..., min_length=2, max_length=180)
    description: Optional[str] = None
    owner_id: Optional[int] = None
    planned_date: date
    actual_date: Optional[date] = None
    status: str = Field("Pending", pattern="^(Pending|In Progress|Completed|Overdue)$")
    dependency_milestone_id: Optional[int] = None


class MilestoneCreate(MilestoneBase):
    pass


class MilestoneUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=2, max_length=180)
    description: Optional[str] = None
    owner_id: Optional[int] = None
    planned_date: Optional[date] = None
    actual_date: Optional[date] = None
    status: Optional[str] = Field(None, pattern="^(Pending|In Progress|Completed|Overdue)$")
    dependency_milestone_id: Optional[int] = None


class MilestoneOut(MilestoneBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
    owner_name: Optional[str] = None
    project_name: Optional[str] = None
    is_overdue: bool = False
