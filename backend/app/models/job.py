from datetime import datetime
from typing import Optional

from sqlalchemy import Column
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel


class Job(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    source_site: str = Field(index=True, max_length=100)
    source_job_id: str = Field(index=True, max_length=255)

    company_name_raw: str
    company_name_normalized: str = Field(index=True)

    job_title_raw: str
    job_title_normalized: str = Field(index=True)

    employment_type: Optional[str] = None
    location_raw: Optional[str] = None
    location_normalized: Optional[str] = Field(default=None, index=True)

    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_text: Optional[str] = None

    description_raw: str
    description_summary: Optional[str] = None
    requirements: Optional[str] = None
    benefits: Optional[str] = None

    job_features: dict = Field(default_factory=dict, sa_column=Column(JSONB))

    url: str
    is_active: bool = Field(default=True)

    fetched_at: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class JobDuplicate(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    job_id: int = Field(index=True)
    duplicate_group_id: Optional[str] = Field(default=None, index=True)
    duplicate_status: str = Field(default="non_duplicate", index=True)
    confidence: float = Field(default=0.0)
    reason: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
