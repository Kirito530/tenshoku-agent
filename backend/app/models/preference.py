from datetime import datetime
from typing import Optional

from sqlalchemy import Column
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel


class UserPreference(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, unique=True)

    desired_job_types: dict = Field(default_factory=dict, sa_column=Column(JSONB))
    desired_industries: dict = Field(default_factory=dict, sa_column=Column(JSONB))
    desired_locations: dict = Field(default_factory=dict, sa_column=Column(JSONB))
    desired_employment_types: dict = Field(default_factory=dict, sa_column=Column(JSONB))

    work_style: dict = Field(default_factory=dict, sa_column=Column(JSONB))
    must_have_conditions: dict = Field(default_factory=dict, sa_column=Column(JSONB))
    avoid_conditions: dict = Field(default_factory=dict, sa_column=Column(JSONB))
    priority_weights: dict = Field(default_factory=dict, sa_column=Column(JSONB))

    profile_summary: dict = Field(default_factory=dict, sa_column=Column(JSONB))

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
