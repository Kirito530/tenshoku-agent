from difflib import SequenceMatcher
from itertools import combinations

from sqlmodel import Session, delete, select

from app.models.job import Job, JobDuplicate


def similarity(a: str | None, b: str | None) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def salary_close(job1: Job, job2: Job) -> bool:
    if job1.salary_min is None or job2.salary_min is None:
        return False
    return abs(job1.salary_min - job2.salary_min) <= 80


def judge_pair(job1: Job, job2: Job):
    same_company = job1.company_name_normalized == job2.company_name_normalized
    title_sim = similarity(job1.job_title_normalized, job2.job_title_normalized)
    desc_sim = similarity(job1.description_summary or job1.description_raw, job2.description_summary or job2.description_raw)
    same_location = (job1.location_normalized or "") == (job2.location_normalized or "")
    same_employment = (job1.employment_type or "") == (job2.employment_type or "")
    salary_near = salary_close(job1, job2)

    if same_company and title_sim >= 0.90 and desc_sim >= 0.82 and same_location and same_employment:
        confidence = 0.75
        if salary_near:
            confidence += 0.1
        return "duplicate", min(confidence, 0.99), "同一企業かつ求人内容がかなり近いです"

    if same_company and (title_sim < 0.75 or desc_sim < 0.65):
        return "non_duplicate", 0.75, "同一企業ですが、職種名または仕事内容の差が大きいです"

    if (not same_company) and title_sim >= 0.92 and desc_sim >= 0.88 and same_location:
        confidence = 0.65
        return "needs_review", confidence, "企業名は異なりますが、仕事内容がかなり似ています"

    return "non_duplicate", 0.55, "重複とみなすほどの類似性はありません"


def run_dedup(session: Session):
    session.exec(delete(JobDuplicate))
    session.commit()

    jobs = session.exec(select(Job).order_by(Job.id)).all()
    created = []
    group_counter = 1

    for job1, job2 in combinations(jobs, 2):
        status, confidence, reason = judge_pair(job1, job2)

        if status == "duplicate":
            group_id = f"DUP-{group_counter:03d}"
            group_counter += 1

            created.append(
                JobDuplicate(
                    job_id=job1.id,
                    duplicate_group_id=group_id,
                    duplicate_status="duplicate",
                    confidence=confidence,
                    reason=f"{reason} / pair:{job1.id}-{job2.id}",
                )
            )
            created.append(
                JobDuplicate(
                    job_id=job2.id,
                    duplicate_group_id=group_id,
                    duplicate_status="duplicate",
                    confidence=confidence,
                    reason=f"{reason} / pair:{job1.id}-{job2.id}",
                )
            )
        elif status == "needs_review":
            created.append(
                JobDuplicate(
                    job_id=job1.id,
                    duplicate_group_id=None,
                    duplicate_status="needs_review",
                    confidence=confidence,
                    reason=f"{reason} / pair:{job1.id}-{job2.id}",
                )
            )
            created.append(
                JobDuplicate(
                    job_id=job2.id,
                    duplicate_group_id=None,
                    duplicate_status="needs_review",
                    confidence=confidence,
                    reason=f"{reason} / pair:{job1.id}-{job2.id}",
                )
            )

    for item in created:
        session.add(item)

    session.commit()

    for item in created:
        session.refresh(item)

    return created


def list_dedup_results(session: Session):
    statement = select(JobDuplicate).order_by(JobDuplicate.id)
    return session.exec(statement).all()
