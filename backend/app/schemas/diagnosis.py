from typing import List
from pydantic import BaseModel


class DiagnosisAnswerItem(BaseModel):
    question_id: str
    answer_value: int


class DiagnosisSubmitRequest(BaseModel):
    user_id: int
    answers: List[DiagnosisAnswerItem]


class DiagnosisScoreResponseItem(BaseModel):
    axis_key: str
    score: int


class DiagnosisResultResponse(BaseModel):
    user_id: int
    scores: List[DiagnosisScoreResponseItem]
