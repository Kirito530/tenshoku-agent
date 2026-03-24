from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.db.session import get_session
from app.schemas.preference import UserPreferenceResponse, UserPreferenceUpsertRequest
from app.services.preference_service import get_preference, upsert_preference

router = APIRouter(prefix="/preferences", tags=["preferences"])


@router.get("/{user_id}", response_model=UserPreferenceResponse)
def fetch_preference(user_id: int, session: Session = Depends(get_session)):
    preference = get_preference(session, user_id)
    if not preference:
        raise HTTPException(status_code=404, detail="preference not found")

    return UserPreferenceResponse(
        user_id=preference.user_id,
        desired_job_types=preference.desired_job_types,
        desired_industries=preference.desired_industries,
        desired_locations=preference.desired_locations,
        desired_employment_types=preference.desired_employment_types,
        work_style=preference.work_style,
        must_have_conditions=preference.must_have_conditions,
        avoid_conditions=preference.avoid_conditions,
        priority_weights=preference.priority_weights,
        profile_summary=preference.profile_summary,
    )


@router.post("", response_model=UserPreferenceResponse)
def create_or_update_preference(
    payload: UserPreferenceUpsertRequest,
    session: Session = Depends(get_session),
):
    preference = upsert_preference(session, payload.model_dump())
    return UserPreferenceResponse(
        user_id=preference.user_id,
        desired_job_types=preference.desired_job_types,
        desired_industries=preference.desired_industries,
        desired_locations=preference.desired_locations,
        desired_employment_types=preference.desired_employment_types,
        work_style=preference.work_style,
        must_have_conditions=preference.must_have_conditions,
        avoid_conditions=preference.avoid_conditions,
        priority_weights=preference.priority_weights,
        profile_summary=preference.profile_summary,
    )
