from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session

from app.db.session import get_session
from app.services.ai_service import generate_and_save_profile_analysis
from app.services.preference_service import get_preference

router = APIRouter(prefix="/ai", tags=["ai"])


class ProfileAnalysisResponse(BaseModel):
    analysis: dict[str, Any]


@router.get("/profile-analysis/{user_id}", response_model=ProfileAnalysisResponse)
def get_profile_analysis(user_id: int, session: Session = Depends(get_session)):
    preference = get_preference(session, user_id)
    if not preference:
        raise HTTPException(status_code=404, detail="preference not found")

    profile_summary = preference.profile_summary or {}
    analysis = profile_summary.get("ai_analysis")
    if not analysis:
        raise HTTPException(status_code=404, detail="ai analysis not found")

    return ProfileAnalysisResponse(analysis=analysis)


@router.post("/profile-analysis/{user_id}", response_model=ProfileAnalysisResponse)
async def run_profile_analysis(user_id: int, session: Session = Depends(get_session)):
    try:
        analysis = await generate_and_save_profile_analysis(session, user_id)
        return ProfileAnalysisResponse(analysis=analysis)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI分析中にエラーが発生しました: {e}")
