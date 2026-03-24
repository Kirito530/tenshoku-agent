from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.db.session import get_session
from app.schemas.job import JobFeatureSummary, JobRecommendationItem, JobResponse
from app.services.job_service import (
    build_feature_summary,
    get_job,
    list_jobs,
    recommend_jobs,
    seed_sample_jobs,
)

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/seed", response_model=List[JobResponse])
def seed_jobs(session: Session = Depends(get_session)):
    jobs = seed_sample_jobs(session)
    return [
        JobResponse(
            id=job.id,
            source_site=job.source_site,
            source_job_id=job.source_job_id,
            company_name_raw=job.company_name_raw,
            company_name_normalized=job.company_name_normalized,
            job_title_raw=job.job_title_raw,
            job_title_normalized=job.job_title_normalized,
            employment_type=job.employment_type,
            location_raw=job.location_raw,
            location_normalized=job.location_normalized,
            salary_min=job.salary_min,
            salary_max=job.salary_max,
            salary_text=job.salary_text,
            description_raw=job.description_raw,
            description_summary=job.description_summary,
            requirements=job.requirements,
            benefits=job.benefits,
            job_features=job.job_features,
            feature_summary=JobFeatureSummary(**build_feature_summary(job)),
            url=job.url,
            is_active=job.is_active,
        )
        for job in jobs
    ]


@router.get("", response_model=List[JobResponse])
def fetch_jobs(session: Session = Depends(get_session)):
    jobs = list_jobs(session)
    return [
        JobResponse(
            id=job.id,
            source_site=job.source_site,
            source_job_id=job.source_job_id,
            company_name_raw=job.company_name_raw,
            company_name_normalized=job.company_name_normalized,
            job_title_raw=job.job_title_raw,
            job_title_normalized=job.job_title_normalized,
            employment_type=job.employment_type,
            location_raw=job.location_raw,
            location_normalized=job.location_normalized,
            salary_min=job.salary_min,
            salary_max=job.salary_max,
            salary_text=job.salary_text,
            description_raw=job.description_raw,
            description_summary=job.description_summary,
            requirements=job.requirements,
            benefits=job.benefits,
            job_features=job.job_features,
            feature_summary=JobFeatureSummary(**build_feature_summary(job)),
            url=job.url,
            is_active=job.is_active,
        )
        for job in jobs
    ]


@router.get("/{job_id}", response_model=JobResponse)
def fetch_job(job_id: int, session: Session = Depends(get_session)):
    job = get_job(session, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="job not found")

    return JobResponse(
        id=job.id,
        source_site=job.source_site,
        source_job_id=job.source_job_id,
        company_name_raw=job.company_name_raw,
        company_name_normalized=job.company_name_normalized,
        job_title_raw=job.job_title_raw,
        job_title_normalized=job.job_title_normalized,
        employment_type=job.employment_type,
        location_raw=job.location_raw,
        location_normalized=job.location_normalized,
        salary_min=job.salary_min,
        salary_max=job.salary_max,
        salary_text=job.salary_text,
        description_raw=job.description_raw,
        description_summary=job.description_summary,
        requirements=job.requirements,
        benefits=job.benefits,
        job_features=job.job_features,
        feature_summary=JobFeatureSummary(**build_feature_summary(job)),
        url=job.url,
        is_active=job.is_active,
    )


@router.get("/recommendations/{user_id}", response_model=List[JobRecommendationItem])
def fetch_recommendations(user_id: int, session: Session = Depends(get_session)):
    return recommend_jobs(session, user_id)
