from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class DiagnosisAnswer(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    question_id: str = Field(index=True, max_length=100)
    answer_value: int
    created_at: datetime = Field(default_factory=datetime.utcnow)


class DiagnosisScore(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    axis_key: str = Field(index=True, max_length=100)
    score: int
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
