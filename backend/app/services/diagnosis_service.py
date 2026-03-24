from collections import defaultdict

from sqlmodel import Session, delete, select

from app.core.diagnosis_questions import DIAGNOSIS_QUESTIONS
from app.models.diagnosis import DiagnosisAnswer, DiagnosisScore


QUESTION_MAP = {q["id"]: q for q in DIAGNOSIS_QUESTIONS}


def save_answers_and_calculate_scores(session: Session, user_id: int, answers: list[dict]):
    session.exec(delete(DiagnosisAnswer).where(DiagnosisAnswer.user_id == user_id))
    session.exec(delete(DiagnosisScore).where(DiagnosisScore.user_id == user_id))

    raw_scores = defaultdict(int)
    axis_counts = defaultdict(int)

    for item in answers:
        question_id = item["question_id"]
        answer_value = item["answer_value"]

        question = QUESTION_MAP.get(question_id)
        if not question:
            continue

        session.add(
            DiagnosisAnswer(
                user_id=user_id,
                question_id=question_id,
                answer_value=answer_value,
            )
        )

        raw_scores[question["axis_key"]] += answer_value * question["direction"]
        axis_counts[question["axis_key"]] += 1

    session.commit()

    saved_scores = []
    for axis_key, total in raw_scores.items():
        count = axis_counts[axis_key]
        max_abs = count * 2
        normalized = int((total / max_abs) * 100) if max_abs else 0

        score = DiagnosisScore(
            user_id=user_id,
            axis_key=axis_key,
            score=normalized,
        )
        session.add(score)
        saved_scores.append(score)

    session.commit()

    return saved_scores


def get_scores(session: Session, user_id: int):
    statement = select(DiagnosisScore).where(DiagnosisScore.user_id == user_id)
    return session.exec(statement).all()
