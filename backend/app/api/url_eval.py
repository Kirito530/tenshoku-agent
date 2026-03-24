from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.db.session import get_session
from app.schemas.url_eval import UrlEvaluationRequest, UrlEvaluationResponse
from app.services.url_eval_service import evaluate_job_url

router = APIRouter(prefix="/url-eval", tags=["url-eval"])


@router.post("", response_model=UrlEvaluationResponse)
async def evaluate_url(
    payload: UrlEvaluationRequest,
    session: Session = Depends(get_session),
):
    try:
        result = await evaluate_job_url(session, payload.user_id, str(payload.url))
        return UrlEvaluationResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        raise HTTPException(status_code=500, detail="URL評価中にエラーが発生しました")
