from __future__ import annotations

import re
from typing import Optional

import httpx
from bs4 import BeautifulSoup


STANDBY_RESULT_URLS = {
    "default": "https://jp.stanby.com/r_77f37e6ff3e3a07788f1c08925a9a3f3",  # 正社員
    "事務": "https://jp.stanby.com/r_36b1f46352fc2088543f999947c9a431",
    "営業": "https://jp.stanby.com/r_8050fee79bba199b4dbfadbc25787702",
    "人事": "https://jp.stanby.com/r_684362d566f9703752037f0a223f8a6a",
    "製造": "https://jp.stanby.com/r_5c67f227618bec1b1554dcde2d5baeee",
    "マーケティング": "https://jp.stanby.com/r_224c8b334393be5033af1e9d170b20cd",
    "企画": "https://jp.stanby.com/r_0e2cf260f107f125466aac479a1ffded",
}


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


def normalize_text(text: str) -> str:
    return (text or "").lower().strip()


def choose_stanby_result_urls(desired_job_types: list[str]) -> list[str]:
    if not desired_job_types:
        return [STANDBY_RESULT_URLS["default"], STANDBY_RESULT_URLS["事務"], STANDBY_RESULT_URLS["営業"]]

    matched_urls: list[str] = []

    for item in desired_job_types:
        value = normalize_text(item)

        if any(k in value for k in ["事務", "受付", "総務", "秘書"]):
            matched_urls.append(STANDBY_RESULT_URLS["事務"])
        if any(k in value for k in ["営業", "コール", "キャリアアドバイザー", "販売"]):
            matched_urls.append(STANDBY_RESULT_URLS["営業"])
        if any(k in value for k in ["人事", "採用", "労務", "経理", "財務"]):
            matched_urls.append(STANDBY_RESULT_URLS["人事"])
        if any(k in value for k in ["製造", "工場", "生産", "軽作業"]):
            matched_urls.append(STANDBY_RESULT_URLS["製造"])
        if any(k in value for k in ["マーケ", "広報", "広告"]):
            matched_urls.append(STANDBY_RESULT_URLS["マーケティング"])
        if any(k in value for k in ["企画", "商品企画", "事業企画", "経営企画"]):
            matched_urls.append(STANDBY_RESULT_URLS["企画"])
        if any(k in value for k in ["エンジニア", "it", "web", "バックエンド", "フロントエンド", "インフラ"]):
            matched_urls.append(STANDBY_RESULT_URLS["default"])

    if not matched_urls:
        matched_urls = [STANDBY_RESULT_URLS["default"], STANDBY_RESULT_URLS["事務"], STANDBY_RESULT_URLS["営業"]]

    # 重複除去
    out = []
    seen = set()
    for url in matched_urls:
        if url in seen:
            continue
        seen.add(url)
        out.append(url)

    return out[:3]


def is_location_line(line: str) -> bool:
    return any(token in line for token in ["都", "道", "府", "県", "市", "区", "駅", "徒歩"])


def is_salary_line(line: str) -> bool:
    return any(token in line for token in ["月給", "年収", "時給", "日給", "円", "万円"])


def is_employment_line(line: str) -> bool:
    return any(token in line for token in ["正社員", "契約社員", "派遣社員", "アルバイト", "パート", "業務委託", "新卒"])


def is_work_style_line(line: str) -> bool:
    return any(token in line for token in ["土日休み", "週休", "残業", "在宅", "リモート", "フルリモート", "シフト制", "フレックス"])


def is_benefit_line(line: str) -> bool:
    return any(token in line for token in [
        "交通費支給", "社会保険", "雇用保険", "厚生年金", "昇給", "賞与", "研修あり",
        "資格取得支援", "退職金", "住宅手当", "産休", "育休", "社保完備"
    ])


def parse_stanby_card_text(block_text: str, url: str) -> Optional[dict]:
    lines = [clean_text(x) for x in block_text.split("\n") if clean_text(x)]
    if len(lines) < 3:
        return None

    title = lines[0]
    company_name = None
    location = None
    salary_text = None
    employment_type = None
    work_style: list[str] = []
    benefits: list[str] = []
    description_parts: list[str] = []

    # 会社名: タイトル直後で、勤務地/給与/雇用形態ではない行
    for line in lines[1:6]:
        if is_location_line(line) or is_salary_line(line) or is_employment_line(line):
            continue
        company_name = line
        break

    for line in lines:
        if not location and is_location_line(line):
            location = line
            continue
        if not salary_text and is_salary_line(line):
            salary_text = line
            continue
        if not employment_type and is_employment_line(line):
            employment_type = line
            continue
        if is_work_style_line(line):
            work_style.append(line)
            continue
        if is_benefit_line(line):
            benefits.append(line)
            continue
        if line.startswith("仕事内容"):
            description_parts.append(line.replace("仕事内容", "").strip())
            continue

    # 仕事内容が別行に続く場合
    for idx, line in enumerate(lines):
        if line.startswith("仕事内容"):
            for item in lines[idx + 1: idx + 6]:
                if is_location_line(item) or is_salary_line(item) or is_employment_line(item):
                    break
                description_parts.append(item)
            break

    description_full = "\n".join([x for x in description_parts if x]) if description_parts else "\n".join(lines[:12])

    if not title:
        title = "職種名未取得"
    if not company_name:
        company_name = "会社名未取得"

    requirements = []
    preferred_skills = []

    source_text = "\n".join(lines)
    for line in lines:
        if any(k in line for k in ["応募資格", "必須", "経験", "学歴", "資格"]):
            requirements.append(line)
        if any(k in line for k in ["歓迎", "尚可", "あると良い", "経験者優遇"]):
            preferred_skills.append(line)

    for keyword in ["営業", "接客", "事務", "経理", "人事", "企画", "Excel", "PowerPoint", "Python", "Java", "施工管理", "製造"]:
        if keyword.lower() in source_text.lower():
            requirements.append(f"関連キーワード: {keyword}")

    def unique_keep_order(items: list[str]) -> list[str]:
        seen = set()
        out = []
        for item in items:
            item = clean_text(item)
            if not item or item in seen:
                continue
            seen.add(item)
            out.append(item)
        return out

    return {
        "source_site": "stanby",
        "company_name": company_name,
        "job_title": title,
        "employment_type": employment_type,
        "location": location,
        "salary_text": salary_text,
        "description_summary": shorten_summary(description_full, 220),
        "description_full": description_full,
        "description_raw": description_full,
        "requirements": unique_keep_order(requirements)[:6],
        "preferred_skills": unique_keep_order(preferred_skills)[:5],
        "work_style": unique_keep_order(work_style)[:5],
        "benefits": unique_keep_order(benefits)[:5],
        "url": url,
    }


async def fetch_stanby_result_jobs(result_url: str, max_candidates: int = 12) -> list[dict]:
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; JobAgentMVP/1.0; +local-dev)",
    }

    async with httpx.AsyncClient(timeout=20.0, headers=headers, follow_redirects=True) as client:
        response = await client.get(result_url)
        response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    results: list[dict] = []

    anchors = soup.find_all("a", href=True)
    seen_urls = set()

    for a in anchors:
        href = a["href"]
        if "/jobs/" not in href:
            continue

        url = href if href.startswith("http") else f"https://jp.stanby.com{href}"
        if url in seen_urls:
            continue

        title = clean_text(a.get_text(" ", strip=True))
        if not title or len(title) < 8:
            continue

        block = None
        node = a
        for _ in range(5):
            node = node.parent
            if not node:
                break
            block_text = clean_text(node.get_text("\n", strip=True))
            if block_text and len(block_text) >= 40:
                block = block_text
                break

        if not block:
            continue

        parsed = parse_stanby_card_text(block, url)
        if not parsed:
            continue

        seen_urls.add(url)
        results.append(parsed)

        if len(results) >= max_candidates:
            break

    return results
