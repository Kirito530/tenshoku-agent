from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.core.diagnosis_questions import DIAGNOSIS_QUESTIONS
from app.db.session import get_session
from app.schemas.diagnosis import DiagnosisResultResponse, DiagnosisScoreResponseItem, DiagnosisSubmitRequest
from app.services.diagnosis_service import get_scores, save_answers_and_calculate_scores

router = APIRouter(prefix="/diagnosis", tags=["diagnosis"])


@router.get("/questions")
def get_questions():
    return {"questions": DIAGNOSIS_QUESTIONS}


@router.post("/answers", response_model=DiagnosisResultResponse)
def submit_answers(payload: DiagnosisSubmitRequest, session: Session = Depends(get_session)):
    saved_scores = save_answers_and_calculate_scores(
        session=session,
        user_id=payload.user_id,
        answers=[item.model_dump() for item in payload.answers],
    )
    return DiagnosisResultResponse(
        user_id=payload.user_id,
        scores=[
            DiagnosisScoreResponseItem(axis_key=item.axis_key, score=item.score)
            for item in saved_scores
        ],
    )


@router.get("/result/{user_id}", response_model=DiagnosisResultResponse)
def get_result(user_id: int, session: Session = Depends(get_session)):
    scores = get_scores(session, user_id)
    return DiagnosisResultResponse(
        user_id=user_id,
        scores=[
            DiagnosisScoreResponseItem(axis_key=item.axis_key, score=item.score)
            for item in scores
        ],
    )
