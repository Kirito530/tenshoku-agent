from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.db.session import get_session
from app.services.discovery_service import run_discovery

router = APIRouter(prefix="/discovery", tags=["discovery"])


class DiscoveryResponse(BaseModel):
    checked_count: int
    matched_count: int
    saved_count: int
    saved_job_ids: list[int]
    site_breakdown: dict


@router.post("/run/{user_id}", response_model=DiscoveryResponse)
async def run_cross_site_discovery(user_id: int, session: Session = Depends(get_session)):
    try:
        result = await run_discovery(session, user_id=user_id)
        return DiscoveryResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"横断探索中にエラーが発生しました: {e}")
