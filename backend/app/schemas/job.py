from typing import List, Optional
from pydantic import BaseModel


class JobFeatureSummary(BaseModel):
    summary: List[str]
    suitable_for: List[str]
    cautions: List[str]


class JobResponse(BaseModel):
    id: int
    source_site: str
    source_job_id: str
    company_name_raw: str
    company_name_normalized: str
    job_title_raw: str
    job_title_normalized: str
    employment_type: Optional[str] = None
    location_raw: Optional[str] = None
    location_normalized: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_text: Optional[str] = None
    description_raw: str
    description_summary: Optional[str] = None
    requirements: Optional[str] = None
    benefits: Optional[str] = None
    job_features: dict
    feature_summary: Optional[JobFeatureSummary] = None
    url: str
    is_active: bool


class JobRecommendationItem(BaseModel):
    job_id: int
    job_title: str
    company_name: str
    source_site: str
    salary_text: Optional[str] = None
    location: Optional[str] = None
    employment_type: Optional[str] = None
    score: float
    reasons: List[str]
    warnings: List[str]
    url: str
    duplicate_group_id: Optional[str] = None
    duplicate_count: int = 0
    eligibility_label: Optional[str] = None
    eligibility_reasons: List[str] = []
    strong_condition_match: bool = False
    recommendation_bucket: str = "reference"
