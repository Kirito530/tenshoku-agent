from __future__ import annotations

import json
import re
from typing import Optional
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup
from sqlmodel import Session

from app.models.job import Job
from app.services.job_service import get_user_preference, get_user_scores_map, score_job_for_user


GREEN_ALLOWED_HOSTS = {"www.green-japan.com", "green-japan.com"}


def is_supported_green_url(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return False
    if parsed.netloc not in GREEN_ALLOWED_HOSTS:
        return False
    return "/company/" in parsed.path or "/detail" in parsed.path or "/job/" in parsed.path


def clean_text(text: Optional[str]) -> Optional[str]:
    if not text:
        return None
    text = text.replace("\\n", "\n")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()
    return text or None


def shorten_summary(text: Optional[str], max_len: int = 220) -> Optional[str]:
    text = clean_text(text)
    if not text:
        return None
    plain = re.sub(r"\s+", " ", text).strip()
    if len(plain) <= max_len:
        return plain
    return plain[:max_len].rstrip("。 、,") + "…"


def normalize_company_name(text: Optional[str]) -> Optional[str]:
    text = clean_text(text)
    if not text:
        return None

    text = re.split(r"勤務地|年収|求人|中途採用|会員登録|ログイン", text)[0]
    text = clean_text(text)

    company_patterns = [
        r"(株式会社[^\s｜|/\-]{1,50})",
        r"(有限会社[^\s｜|/\-]{1,50})",
        r"([A-Za-z0-9&.,' ]{2,50}\s(?:Inc\.?|Corporation|Corp\.?|Ltd\.?|LLC))",
    ]
    for pattern in company_patterns:
        m = re.search(pattern, text or "")
        if m:
            return clean_text(m.group(1))

    if len(text or "") <= 50:
        return text
    return None


def extract_json_ld(soup: BeautifulSoup) -> dict:
    result = {}

    scripts = soup.find_all("script", attrs={"type": "application/ld+json"})
    for script in scripts:
        raw = script.string or script.get_text(strip=True)
        if not raw:
            continue

        try:
            data = json.loads(raw)
        except Exception:
            continue

        items = data if isinstance(data, list) else [data]

        for item in items:
            if not isinstance(item, dict):
                continue

            title = item.get("title") or item.get("name")
            hiring_org = item.get("hiringOrganization")
            company = None
            if isinstance(hiring_org, dict):
                company = hiring_org.get("name")
            elif isinstance(hiring_org, str):
                company = hiring_org

            location = None
            job_location = item.get("jobLocation")
            if isinstance(job_location, list) and job_location:
                loc = job_location[0]
                if isinstance(loc, dict):
                    addr = loc.get("address")
                    if isinstance(addr, dict):
                        location = (
                            addr.get("addressRegion")
                            or addr.get("streetAddress")
                            or addr.get("addressLocality")
                        )
            elif isinstance(job_location, dict):
                addr = job_location.get("address")
                if isinstance(addr, dict):
                    location = (
                        addr.get("addressRegion")
                        or addr.get("streetAddress")
                        or addr.get("addressLocality")
                    )

            salary_text = None
            base_salary = item.get("baseSalary")
            if isinstance(base_salary, dict):
                val = base_salary.get("value")
                if isinstance(val, dict):
                    min_v = val.get("minValue")
                    max_v = val.get("maxValue")
                    unit = val.get("unitText")
                    if min_v or max_v:
                        salary_text = format_salary(min_v, max_v, unit)

            description = item.get("description")

            if title and not result.get("job_title"):
                result["job_title"] = clean_text(title)
            if company and not result.get("company_name"):
                result["company_name"] = clean_text(company)
            if location and not result.get("location"):
                result["location"] = clean_text(location)
            if salary_text and not result.get("salary_text"):
                result["salary_text"] = clean_text(salary_text)
            if description and not result.get("description_full"):
                result["description_full"] = clean_text(description)

    return result


def extract_meta_description(soup: BeautifulSoup) -> Optional[str]:
    for attrs in [
        {"name": "description"},
        {"property": "og:description"},
        {"name": "twitter:description"},
    ]:
        tag = soup.find("meta", attrs=attrs)
        if tag and tag.get("content"):
            text = clean_text(tag["content"])
            if text:
                return text
    return None


def extract_title_candidates(soup: BeautifulSoup):
    candidates = []

    for attrs in [
        {"property": "og:title"},
        {"name": "twitter:title"},
    ]:
        tag = soup.find("meta", attrs=attrs)
        if tag and tag.get("content"):
            candidates.append(clean_text(tag["content"]))

    if soup.title:
        candidates.append(clean_text(soup.title.get_text(" ", strip=True)))

    return [c for c in candidates if c]


def extract_page_heading(soup: BeautifulSoup) -> Optional[str]:
    for selector in ["h1", "main h1", "article h1"]:
        tag = soup.select_one(selector)
        if tag:
            text = clean_text(tag.get_text(" ", strip=True))
            if text and len(text) <= 180:
                return text
    return None


def is_salary_like(text: str) -> bool:
    text = clean_text(text) or ""
    salary_keywords = ["年収", "月給", "時給", "日給", "給与", "万円", "円"]
    if not any(keyword in text for keyword in salary_keywords):
        return False
    if len(text) > 120:
        return False
    if "採用担当" in text or "会員登録" in text or "ログイン" in text:
        return False
    return True


def format_salary(min_v, max_v, unit) -> Optional[str]:
    def to_man_yen(v):
        try:
            v = float(v)
        except Exception:
            return None
        return int(round(v / 10000))

    unit_text = (unit or "").upper()
    min_man = to_man_yen(min_v) if min_v is not None else None
    max_man = to_man_yen(max_v) if max_v is not None else None

    if unit_text in {"YEAR", "ANNUAL"}:
        if min_man and max_man:
            return f"年収 {min_man}万円〜{max_man}万円"
        if min_man:
            return f"年収 {min_man}万円"
    if unit_text == "MONTH":
        try:
            min_int = int(float(min_v)) if min_v is not None else None
            max_int = int(float(max_v)) if max_v is not None else None
        except Exception:
            min_int = max_int = None
        if min_int and max_int:
            return f"月給 {min_int:,}円〜{max_int:,}円"
        if min_int:
            return f"月給 {min_int:,}円"

    if min_v is not None and max_v is not None:
        return f"{min_v}〜{max_v} {unit or ''}".strip()
    if min_v is not None:
        return f"{min_v} {unit or ''}".strip()
    return None


def extract_best_salary_line(lines: list[str]) -> Optional[str]:
    candidates = [line for line in lines if is_salary_like(line)]
    if not candidates:
        return None

    scored = []
    for line in candidates:
        score = 0
        if "年収" in line:
            score += 4
        if "月給" in line:
            score += 3
        if "万円" in line or "円" in line:
            score += 2
        if re.search(r"\d", line):
            score += 2
        if len(line) <= 80:
            score += 1
        scored.append((score, line))

    scored.sort(key=lambda x: x[0], reverse=True)
    return clean_text(scored[0][1])


def extract_structured_like_fields(lines: list[str]):
    salary_text = extract_best_salary_line(lines)
    location = None
    employment_type = None
    benefits = None

    location_keywords = ["勤務地", "東京都", "大阪府", "神奈川県", "京都府", "兵庫県", "福岡県", "リモート", "在宅"]
    employment_keywords = ["正社員", "契約社員", "業務委託", "雇用形態"]
    benefits_keywords = ["福利厚生", "フレックス", "ハイブリッド", "リモート", "在宅勤務"]

    for line in lines:
        if not location and any(k in line for k in location_keywords):
            location = line
        if not employment_type and any(k in line for k in employment_keywords):
            employment_type = line
        if not benefits and any(k in line for k in benefits_keywords):
            benefits = line

    if location:
        location = re.sub(r"\s*/\s*正社員.*$", "", location)
        location = clean_text(location)

    if employment_type:
        m = re.search(r"(正社員|契約社員|業務委託)", employment_type)
        if m:
            employment_type = clean_text(m.group(1))

    return salary_text, location, employment_type, benefits


def unique_keep_order(items: list[str]) -> list[str]:
    seen = set()
    result = []
    for item in items:
        item = clean_text(item)
        if not item:
            continue
        if item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result


def extract_structured_sections(description_full: Optional[str], lines: list[str]) -> dict:
    text = clean_text(description_full) or ""
    requirements = []
    preferred_skills = []
    work_style = []
    benefits = []

    skill_keywords = [
        "python", "fastapi", "docker", "postgresql", "aws", "gcp", "azure",
        "java", "spring", "next.js", "typescript", "react", "llm", "langchain",
        "インフラ", "バックエンド", "フロントエンド", "ネットワーク", "サーバ", "oracle"
    ]

    source_lines = []
    if text:
        source_lines.extend([clean_text(x) for x in text.split("\n") if clean_text(x)])
    source_lines.extend(lines)

    for line in source_lines:
        low = (line or "").lower()

        if any(k in line for k in ["必須", "応募資格", "求める", "経験", "実務経験", "開発経験"]):
            requirements.append(line)

        if any(k in line for k in ["歓迎", "尚可", "あれば", "望ましい"]):
            preferred_skills.append(line)

        if any(k in line for k in ["リモート", "在宅", "フレックス", "ハイブリッド", "案件選択", "フルリモート"]):
            work_style.append(line)

        if any(k in line for k in ["福利厚生", "手当", "補助", "保証", "資格取得", "利用料金全額負担"]):
            benefits.append(line)

        matched_skills = [k for k in skill_keywords if k in low]
        if matched_skills:
            skill_text = "関連スキル: " + ", ".join(matched_skills[:5])
            if "歓迎" in line or "尚可" in line:
                preferred_skills.append(skill_text)
            else:
                requirements.append(skill_text)

    # 長すぎる行は少しだけ絞る
    requirements = [x for x in requirements if len(x) <= 180][:6]
    preferred_skills = [x for x in preferred_skills if len(x) <= 180][:5]
    work_style = [x for x in work_style if len(x) <= 180][:5]
    benefits = [x for x in benefits if len(x) <= 180][:5]

    return {
        "requirements": unique_keep_order(requirements),
        "preferred_skills": unique_keep_order(preferred_skills),
        "work_style": unique_keep_order(work_style),
        "benefits": unique_keep_order(benefits),
    }


def infer_job_features(
    job_title: str,
    description_raw: str,
    benefits: Optional[str],
    employment_type: Optional[str],
    location: Optional[str],
    salary_text: Optional[str],
):
    text = " ".join(
        [
            job_title or "",
            description_raw or "",
            benefits or "",
            employment_type or "",
            location or "",
            salary_text or "",
        ]
    ).lower()

    challenge_score = 0
    autonomy_score = 0
    collaboration_score = 0
    environment_score = 0
    specialization_score = 0
    meaning_score = 0
    remote_score = 0
    stability_score = 0

    challenge_keywords = ["新規", "挑戦", "成長", "立ち上げ", "裁量", "変化", "探索", "企画"]
    stable_keywords = ["安定", "運用", "保守", "既存", "ルール", "手順"]
    autonomy_keywords = ["裁量", "自律", "主体", "オーナー", "案件選択"]
    rule_keywords = ["手順", "ルール", "運用", "マニュアル", "明確"]
    collab_keywords = ["チーム", "連携", "協働", "顧客折衝", "社内調整"]
    solo_keywords = ["黙々", "個人", "集中"]
    environment_keywords = ["社風", "人間関係", "雰囲気", "働きやすい", "交流"]
    specialist_keywords = ["専門", "深く", "研究", "機械学習", "基盤", "バックエンド", "インフラ"]
    generalist_keywords = ["横断", "幅広", "企画", "事業", "プロダクト全体", "多様"]
    meaning_keywords = ["社会", "価値", "意義", "貢献", "課題解決"]
    remote_keywords = ["リモート", "在宅", "フルリモート", "ハイブリッド", "フレックス"]

    for kw in challenge_keywords:
        if kw in text:
            challenge_score += 18
    for kw in stable_keywords:
        if kw in text:
            challenge_score -= 12
            stability_score += 18

    for kw in autonomy_keywords:
        if kw in text:
            autonomy_score += 18
    for kw in rule_keywords:
        if kw in text:
            autonomy_score -= 12

    for kw in collab_keywords:
        if kw in text:
            collaboration_score += 18
    for kw in solo_keywords:
        if kw in text:
            collaboration_score -= 14

    for kw in environment_keywords:
        if kw in text:
            environment_score += 18

    for kw in specialist_keywords:
        if kw in text:
            specialization_score -= 18
    for kw in generalist_keywords:
        if kw in text:
            specialization_score += 18

    for kw in meaning_keywords:
        if kw in text:
            meaning_score += 16

    for kw in remote_keywords:
        if kw in text:
            remote_score += 22

    def clamp(value: int) -> int:
        return max(-100, min(100, value))

    return {
        "challenge_score": clamp(challenge_score),
        "autonomy_score": clamp(autonomy_score),
        "collaboration_score": clamp(collaboration_score),
        "environment_score": clamp(environment_score),
        "specialization_score": clamp(specialization_score),
        "meaning_score": clamp(meaning_score),
        "remote_score": clamp(remote_score),
        "stability_score": clamp(stability_score),
    }


async def fetch_green_job(url: str) -> dict:
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; JobAgentMVP/1.0; +local-dev)",
    }

    async with httpx.AsyncClient(timeout=15.0, headers=headers, follow_redirects=True) as client:
        response = await client.get(url)
        response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    json_ld = extract_json_ld(soup)
    meta_description = extract_meta_description(soup)
    title_candidates = extract_title_candidates(soup)
    page_heading = extract_page_heading(soup)

    raw_lines = [
        clean_text(line)
        for line in soup.get_text("\n", strip=True).split("\n")
    ]
    lines = [line for line in raw_lines if line]

    salary_text, location, employment_type, benefits_line = extract_structured_like_fields(lines)

    company_name = normalize_company_name(json_ld.get("company_name")) or "会社名未取得"

    job_title = page_heading or clean_text(json_ld.get("job_title"))
    if not job_title and title_candidates:
        job_title = title_candidates[0]
    if not job_title:
        job_title = "職種名未取得"

    location = clean_text(json_ld.get("location")) or location
    salary_text = clean_text(json_ld.get("salary_text")) or salary_text

    description_full = clean_text(json_ld.get("description_full"))
    if not description_full and meta_description:
        description_full = meta_description
    if not description_full:
        long_lines = [line for line in lines if 25 <= len(line) <= 220]
        description_full = "\n".join(long_lines[:6]) if long_lines else None

    description_summary = shorten_summary(description_full, 220)
    description_raw = description_full or description_summary or "求人概要を取得できませんでした。"

    structured = extract_structured_sections(description_full, lines)
    if benefits_line:
        structured["benefits"] = unique_keep_order([benefits_line] + structured["benefits"])

    return {
        "source_site": "green",
        "company_name": company_name,
        "job_title": job_title,
        "employment_type": employment_type,
        "location": location,
        "salary_text": salary_text,
        "description_summary": description_summary,
        "description_full": description_full,
        "description_raw": description_raw,
        "requirements": structured["requirements"],
        "preferred_skills": structured["preferred_skills"],
        "work_style": structured["work_style"],
        "benefits": structured["benefits"],
        "url": url,
    }


def build_temp_job_from_green(parsed: dict) -> Job:
    features = infer_job_features(
        job_title=parsed["job_title"],
        description_raw=parsed["description_raw"],
        benefits=" / ".join(parsed.get("benefits", [])),
        employment_type=parsed.get("employment_type"),
        location=parsed.get("location"),
        salary_text=parsed.get("salary_text"),
    )

    return Job(
        id=-1,
        source_site="green",
        source_job_id="url_eval_temp",
        company_name_raw=parsed["company_name"],
        company_name_normalized=parsed["company_name"].lower().strip(),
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


async def evaluate_job_url(session: Session, user_id: int, url: str):
    if not is_supported_green_url(url):
        raise ValueError("現在は Green の求人詳細URLのみ対応しています。")

    parsed = await fetch_green_job(url)
    temp_job = build_temp_job_from_green(parsed)

    user_scores = get_user_scores_map(session, user_id)
    preference = get_user_preference(session, user_id)
    result = score_job_for_user(temp_job, user_scores, preference)

    return {
        "score": result["score"],
        "reasons": result["reasons"],
        "warnings": result["warnings"],
        "eligibility_label": result.get("eligibility", {}).get("label"),
        "eligibility_reasons": result.get("eligibility", {}).get("reasons", []),
        "evaluated_job": {
            "source_site": "green",
            "company_name": parsed["company_name"],
            "job_title": parsed["job_title"],
            "employment_type": parsed.get("employment_type"),
            "location": parsed.get("location"),
            "salary_text": parsed.get("salary_text"),
            "description_summary": parsed.get("description_summary"),
            "description_full": parsed.get("description_full"),
            "requirements": parsed.get("requirements", []),
            "preferred_skills": parsed.get("preferred_skills", []),
            "work_style": parsed.get("work_style", []),
            "benefits": parsed.get("benefits", []),
            "url": parsed["url"],
        },
    }
