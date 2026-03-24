from typing import Optional
from pydantic import BaseModel


class JobDuplicateResponse(BaseModel):
    id: int
    job_id: int
    duplicate_group_id: Optional[str] = None
    duplicate_status: str
    confidence: float
    reason: Optional[str] = None
