from pydantic import BaseModel, Field


class UserPreferenceUpsertRequest(BaseModel):
    user_id: int
    desired_job_types: dict = Field(default_factory=dict)
    desired_industries: dict = Field(default_factory=dict)
    desired_locations: dict = Field(default_factory=dict)
    desired_employment_types: dict = Field(default_factory=dict)
    work_style: dict = Field(default_factory=dict)
    must_have_conditions: dict = Field(default_factory=dict)
    avoid_conditions: dict = Field(default_factory=dict)
    priority_weights: dict = Field(default_factory=dict)
    profile_summary: dict = Field(default_factory=dict)


class UserPreferenceResponse(BaseModel):
    user_id: int
    desired_job_types: dict
    desired_industries: dict
    desired_locations: dict
    desired_employment_types: dict
    work_style: dict
    must_have_conditions: dict
    avoid_conditions: dict
    priority_weights: dict
    profile_summary: dict
