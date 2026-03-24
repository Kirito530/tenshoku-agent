from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from sqlmodel import Session, select

from app.models.job import Job
from app.services.job_service import get_user_preference
from app.services.url_eval_service import fetch_green_job, infer_job_features
from app.services.standby_service import choose_stanby_result_urls, fetch_stanby_result_jobs


GREEN_SEARCH_URL = "https://www.green-japan.com/search"


def normalize_text(text: str) -> str:
    return (text or "").lower().strip()


def extract_green_job_cards(html: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    cards: list[dict[str, str]] = []

    for a in soup.find_all("a", href=True):
        href = a["href"]
        if not re.search(r"/company/\d+/job/\d+", href):
            continue

        text = a.get_text(" ", strip=True)
        if not text or len(text) < 20:
            continue

        cards.append({
            "url": urljoin("https://www.green-japan.com", href),
            "text": text,
        })

    seen = set()
    unique_cards = []
    for card in cards:
        if card["url"] in seen:
            continue
        seen.add(card["url"])
        unique_cards.append(card)

    return unique_cards


def score_preference_match_from_text(text: str, preference) -> tuple[int, list[str], dict]:
    if not preference:
        return 0, [], {
            "job_type_match": False,
            "industry_match": False,
            "location_match": False,
            "employment_match": False,
        }

    desired_job_types = preference.desired_job_types.get("items", [])
    desired_industries = preference.desired_industries.get("items", [])
    desired_locations = preference.desired_locations.get("items", [])
    desired_employment_types = preference.desired_employment_types.get("items", [])
    work_style = preference.work_style or {}

    normalized = normalize_text(text)
    score = 0
    reasons: list[str] = []
    flags = {
        "job_type_match": False,
        "industry_match": False,
        "location_match": False,
        "employment_match": False,
    }

    if desired_job_types:
        matched = False
        for item in desired_job_types:
            token = normalize_text(item)
            if token and token in normalized:
                score += 10
                reasons.append(f"希望職種「{item}」に近い")
                matched = True
                flags["job_type_match"] = True
                break
        if not matched:
            score -= 10

    if desired_industries:
        matched = False
        for item in desired_industries:
            token = normalize_text(item)
            if token and token in normalized:
                score += 6
                reasons.append(f"希望業界「{item}」に関連")
                matched = True
                flags["industry_match"] = True
                break
        if not matched:
            score -= 6

    if desired_locations:
        for item in desired_locations:
            token = normalize_text(item)
            if token and token in normalized:
                score += 4
                reasons.append(f"希望勤務地「{item}」と一致")
                flags["location_match"] = True
                break

    if desired_employment_types:
        for item in desired_employment_types:
            token = normalize_text(item)
            if token and token in normalized:
                score += 3
                reasons.append(f"希望雇用形態「{item}」と一致")
                flags["employment_match"] = True
                break

    if work_style.get("remote") and any(k in normalized for k in ["リモート", "在宅", "フルリモート"]):
        score += 3
    if work_style.get("hybrid") and "ハイブリッド" in normalized:
        score += 2

    return score, reasons, flags


def score_preference_match_from_detail(parsed: dict[str, Any], preference) -> tuple[int, list[str], dict]:
    if not preference:
        return 0, [], {
            "job_type_match": False,
            "industry_match": False,
            "location_match": False,
            "employment_match": False,
        }

    desired_job_types = preference.desired_job_types.get("items", [])
    desired_industries = preference.desired_industries.get("items", [])
    desired_locations = preference.desired_locations.get("items", [])
    desired_employment_types = preference.desired_employment_types.get("items", [])
    work_style = preference.work_style or {}

    title = parsed.get("job_title") or ""
    location = parsed.get("location") or ""
    employment_type = parsed.get("employment_type") or ""
    description = parsed.get("description_raw") or ""
    benefits = " ".join(parsed.get("benefits", [])) if isinstance(parsed.get("benefits"), list) else (parsed.get("benefits") or "")
    whole_text = f"{title}\n{location}\n{employment_type}\n{description}\n{benefits}"
    normalized = normalize_text(whole_text)

    score = 0
    reasons: list[str] = []
    flags = {
        "job_type_match": False,
        "industry_match": False,
        "location_match": False,
        "employment_match": False,
    }

    if desired_job_types:
        matched = False
        for item in desired_job_types:
            token = normalize_text(item)
            if token and token in normalized:
                score += 8
                reasons.append(f"詳細内容でも希望職種「{item}」に近い")
                matched = True
                flags["job_type_match"] = True
                break
        if not matched:
            score -= 8

    if desired_industries:
        matched = False
        for item in desired_industries:
            token = normalize_text(item)
            if token and token in normalized:
                score += 5
                reasons.append(f"詳細内容でも希望業界「{item}」に関連")
                matched = True
                flags["industry_match"] = True
                break
        if not matched:
            score -= 5

    if desired_locations:
        for item in desired_locations:
            token = normalize_text(item)
            if token and token in normalize_text(location):
                score += 3
                reasons.append(f"詳細内容でも希望勤務地「{item}」と一致")
                flags["location_match"] = True
                break

    if desired_employment_types:
        for item in desired_employment_types:
            token = normalize_text(item)
            if token and token == normalize_text(employment_type):
                score += 2
                reasons.append(f"詳細内容でも希望雇用形態「{item}」と一致")
                flags["employment_match"] = True
                break

    if work_style.get("remote") and any(k in normalized for k in ["リモート", "在宅", "フルリモート"]):
        score += 2

    return score, reasons, flags


def passes_discovery_gate(flags: dict, preference) -> bool:
    if not preference:
        return True

    desired_job_types = preference.desired_job_types.get("items", [])
    desired_industries = preference.desired_industries.get("items", [])

    # 希望職種があるなら最低限そこは一致してほしい
    if desired_job_types and not flags["job_type_match"]:
        return False

    # 希望業界も入っているなら、業界一致もほしい
    if desired_industries and not flags["industry_match"]:
        return False

    return True


def build_job_model(parsed: dict[str, Any], source_job_id: str) -> Job:
    features = infer_job_features(
        job_title=parsed["job_title"],
        description_raw=parsed["description_raw"],
        benefits=" / ".join(parsed.get("benefits", [])),
        employment_type=parsed.get("employment_type"),
        location=parsed.get("location"),
        salary_text=parsed.get("salary_text"),
    )

    return Job(
        source_site=parsed["source_site"],
        source_job_id=source_job_id,
        company_name_raw=parsed["company_name"],
        company_name_normalized=(parsed["company_name"] or "").lower().strip(),
        job_title_raw=parsed["job_title"],
        job_title_normalized=parsed["job_title"],
        employment_type=parsed.get("employment_type"),
        location_raw=parsed.get("location"),
        location_normalized=parsed.get("location"),
        salary_min=None,
        salary_max=None,
        salary_text=parsed.get("salary_text"),
        description_raw=parsed["description_raw"],
        description_summary=parsed.get("description_summary"),
        requirements=" / ".join(parsed.get("requirements", [])) if parsed.get("requirements") else None,
        benefits=" / ".join(parsed.get("benefits", [])) if parsed.get("benefits") else None,
        job_features=features,
        url=parsed["url"],
        is_active=True,
    )


async def discover_green_candidates(preference, max_candidates: int = 20) -> list[tuple[int, dict[str, Any], str]]:
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; JobAgentMVP/1.0; +local-dev)",
    }

    async with httpx.AsyncClient(timeout=20.0, headers=headers, follow_redirects=True) as client:
        response = await client.get(GREEN_SEARCH_URL)
        response.raise_for_status()

    cards = extract_green_job_cards(response.text)[:max_candidates]
    scored_cards = []

    for card in cards:
        pre_score, _, _ = score_preference_match_from_text(card["text"], preference)
        scored_cards.append((pre_score, card))

    scored_cards.sort(key=lambda x: x[0], reverse=True)
    top_cards = [card for score, card in scored_cards[:10] if score > -8]

    out = []
    for card in top_cards:
        try:
            parsed = await fetch_green_job(card["url"])
        except Exception:
            continue

        detail_score, _, flags = score_preference_match_from_detail(parsed, preference)
        if not passes_discovery_gate(flags, preference):
            continue

        out.append((detail_score, parsed, card["url"]))
    return out


async def discover_standby_candidates(preference, max_candidates_per_url: int = 8) -> list[tuple[int, dict[str, Any], str]]:
    desired_job_types = preference.desired_job_types.get("items", []) if preference else []
    result_urls = choose_stanby_result_urls(desired_job_types)

    out = []
    for result_url in result_urls:
        try:
            jobs = await fetch_stanby_result_jobs(result_url, max_candidates=max_candidates_per_url)
        except Exception:
            continue

        for parsed in jobs:
            detail_score, _, flags = score_preference_match_from_detail(parsed, preference)
            if not passes_discovery_gate(flags, preference):
                continue
            out.append((detail_score, parsed, parsed["url"]))

    return out


async def run_discovery(session: Session, user_id: int, max_saved: int = 10):
    preference = get_user_preference(session, user_id)

    green_candidates = await discover_green_candidates(preference)
    standby_candidates = await discover_standby_candidates(preference)

    combined = green_candidates + standby_candidates
    combined.sort(key=lambda x: x[0], reverse=True)

    checked_count = len(green_candidates) + len(standby_candidates)
    matched_count = len([c for c in combined if c[0] > 0])

    # 毎回、探索系サイト結果を入れ替える
    existing_discovered = session.exec(
        select(Job).where(Job.source_site.in_(["green", "stanby"]))
    ).all()
    for job in existing_discovered:
        session.delete(job)
    session.commit()

    saved_count = 0
    saved_ids: list[int] = []

    for score, parsed, link in combined[:max_saved]:
        source_job_id = parsed["url"].split("/")[-1].split("?")[0]
        job = build_job_model(parsed, source_job_id)
        session.add(job)
        session.commit()
        session.refresh(job)

        saved_count += 1
        saved_ids.append(job.id)

    return {
        "checked_count": checked_count,
        "matched_count": matched_count,
        "saved_count": saved_count,
        "saved_job_ids": saved_ids,
        "site_breakdown": {
            "green": len(green_candidates),
            "stanby": len(standby_candidates),
        },
    }
