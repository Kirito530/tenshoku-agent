from typing import List, Optional
from pydantic import BaseModel, HttpUrl


class UrlEvaluationRequest(BaseModel):
    user_id: int
    url: HttpUrl


class UrlEvaluatedJob(BaseModel):
    source_site: str
    company_name: str
    job_title: str
    employment_type: Optional[str] = None
    location: Optional[str] = None
    salary_text: Optional[str] = None
    description_summary: Optional[str] = None
    description_full: Optional[str] = None
    requirements: List[str] = []
    preferred_skills: List[str] = []
    work_style: List[str] = []
    benefits: List[str] = []
    url: str


class UrlEvaluationResponse(BaseModel):
    score: float
    reasons: List[str]
    warnings: List[str]
    eligibility_label: Optional[str] = None
    eligibility_reasons: List[str]
    evaluated_job: UrlEvaluatedJob
