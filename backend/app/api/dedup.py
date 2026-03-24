from typing import List

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.db.session import get_session
from app.schemas.dedup import JobDuplicateResponse
from app.services.dedup_service import list_dedup_results, run_dedup

router = APIRouter(prefix="/dedup", tags=["dedup"])


@router.post("/run", response_model=List[JobDuplicateResponse])
def execute_dedup(session: Session = Depends(get_session)):
    items = run_dedup(session)
    return [
        JobDuplicateResponse(
            id=item.id,
            job_id=item.job_id,
            duplicate_group_id=item.duplicate_group_id,
            duplicate_status=item.duplicate_status,
            confidence=item.confidence,
            reason=item.reason,
        )
        for item in items
    ]


@router.get("", response_model=List[JobDuplicateResponse])
def fetch_dedup_results(session: Session = Depends(get_session)):
    items = list_dedup_results(session)
    return [
        JobDuplicateResponse(
            id=item.id,
            job_id=item.job_id,
            duplicate_group_id=item.duplicate_group_id,
            duplicate_status=item.duplicate_status,
            confidence=item.confidence,
            reason=item.reason,
        )
        for item in items
    ]
