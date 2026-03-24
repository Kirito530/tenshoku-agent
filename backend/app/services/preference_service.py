from datetime import datetime

from sqlmodel import Session, select

from app.models.preference import UserPreference


def get_preference(session: Session, user_id: int):
    statement = select(UserPreference).where(UserPreference.user_id == user_id)
    return session.exec(statement).first()


def upsert_preference(session: Session, payload: dict):
    preference = get_preference(session, payload["user_id"])

    if preference:
        preference.desired_job_types = payload.get("desired_job_types", {})
        preference.desired_industries = payload.get("desired_industries", {})
        preference.desired_locations = payload.get("desired_locations", {})
        preference.desired_employment_types = payload.get("desired_employment_types", {})
        preference.work_style = payload.get("work_style", {})
        preference.must_have_conditions = payload.get("must_have_conditions", {})
        preference.avoid_conditions = payload.get("avoid_conditions", {})
        preference.priority_weights = payload.get("priority_weights", {})
        preference.profile_summary = payload.get("profile_summary", {})
        preference.updated_at = datetime.utcnow()
        session.add(preference)
        session.commit()
        session.refresh(preference)
        return preference

    preference = UserPreference(
        user_id=payload["user_id"],
        desired_job_types=payload.get("desired_job_types", {}),
        desired_industries=payload.get("desired_industries", {}),
        desired_locations=payload.get("desired_locations", {}),
        desired_employment_types=payload.get("desired_employment_types", {}),
        work_style=payload.get("work_style", {}),
        must_have_conditions=payload.get("must_have_conditions", {}),
        avoid_conditions=payload.get("avoid_conditions", {}),
        priority_weights=payload.get("priority_weights", {}),
        profile_summary=payload.get("profile_summary", {}),
    )
    session.add(preference)
    session.commit()
    session.refresh(preference)
    return preference
