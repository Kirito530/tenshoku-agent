from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx
from sqlmodel import Session

from app.services.preference_service import get_preference


ROLE_PATTERNS = [
    ("不動産営業", ["不動産営業", "不動産 仲介", "不動産売買", "賃貸営業"]),
    ("法人営業", ["法人営業", "提案営業", "ソリューション営業"]),
    ("個人営業", ["個人営業"]),
    ("営業", ["営業", "セールス"]),
    ("インフラエンジニア", ["インフラエンジニア", "サーバ運用", "ネットワーク運用", "保守運用"]),
    ("バックエンドエンジニア", ["バックエンド", "サーバサイド", "API開発"]),
    ("フロントエンドエンジニア", ["フロントエンド", "React", "Next.js"]),
    ("事務", ["事務", "一般事務", "営業事務"]),
    ("人事", ["人事", "採用", "労務"]),
    ("経理", ["経理", "財務"]),
    ("マーケティング", ["マーケティング", "広報", "広告運用"]),
]

INDUSTRY_PATTERNS = [
    ("不動産", ["不動産", "仲介", "賃貸", "売買"]),
    ("IT・Web", ["IT", "Web", "インフラ", "クラウド", "AWS", "Docker", "Linux"]),
    ("人材", ["人材", "採用", "転職"]),
    ("金融", ["金融", "保険", "証券"]),
    ("建設", ["建設", "施工", "土木"]),
]

SKILL_PATTERNS = [
    ("提案営業", ["提案営業", "提案", "営業"]),
    ("顧客対応", ["顧客対応", "接客", "折衝", "商談"]),
    ("コミュニケーション", ["コミュニケーション", "調整"]),
    ("Excel", ["Excel"]),
    ("PowerPoint", ["PowerPoint"]),
    ("AWS", ["AWS"]),
    ("Docker", ["Docker"]),
    ("Linux", ["Linux"]),
    ("ネットワーク", ["ネットワーク"]),
    ("サーバ運用", ["サーバ運用", "保守運用"]),
    ("プロジェクト管理", ["プロジェクト管理", "進行管理"]),
    ("マネジメント", ["マネジメント", "リーダー", "管理"]),
]

JP_REPLACEMENTS = {
    "not specified": "不明",
    "Not specified": "不明",
    "limited": "限定的",
    "Limited": "限定的",
}


def normalize_text(text: str) -> str:
    return (text or "").strip()


def to_japanese_text(text: str) -> str:
    out = normalize_text(text)
    for src, dst in JP_REPLACEMENTS.items():
        out = out.replace(src, dst)
    return out


def normalize_list(items: Any, max_items: int = 6) -> list[str]:
    if not isinstance(items, list):
        return []

    out: list[str] = []
    seen = set()

    for item in items:
        if item is None:
            continue
        value = to_japanese_text(str(item)).strip(" ・-")
        value = re.sub(r"\s+", " ", value).strip()
        if not value:
            continue
        if value in seen:
            continue
        seen.add(value)
        out.append(value)

    return out[:max_items]


def clean_json_text(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```json", "", text)
    text = re.sub(r"^```", "", text)
    text = re.sub(r"```$", "", text)
    return text.strip()


def safe_parse_json(text: str) -> dict[str, Any]:
    text = clean_json_text(text)
    try:
        return json.loads(text)
    except Exception:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise


def extract_by_patterns(text: str, patterns: list[tuple[str, list[str]]], max_items: int = 6) -> list[str]:
    found = []
    lower = text.lower()
    for label, keywords in patterns:
        if any(keyword.lower() in lower for keyword in keywords):
            if label not in found:
                found.append(label)
    return found[:max_items]


def build_rule_based_profile(profile_summary: dict[str, Any]) -> dict[str, Any]:
    current_role = profile_summary.get("current_role", "") or ""
    work_history = profile_summary.get("work_history", "") or ""
    skills = profile_summary.get("skills", []) or []
    management_experience = bool(profile_summary.get("management_experience"))
    years_of_experience = profile_summary.get("years_of_experience")

    joined = " ".join([current_role, work_history, " ".join(skills)])

    experienced_roles = extract_by_patterns(joined, ROLE_PATTERNS, 6)
    experienced_industries = extract_by_patterns(joined, INDUSTRY_PATTERNS, 6)
    extracted_skills = extract_by_patterns(joined + " " + " ".join(skills), SKILL_PATTERNS, 8)

    strengths = []
    if any(role in experienced_roles for role in ["営業", "法人営業", "個人営業", "不動産営業"]):
        strengths.append("対人折衝や提案の経験を活かしやすいです。")
    if any(role in experienced_roles for role in ["インフラエンジニア", "バックエンドエンジニア", "フロントエンドエンジニア"]):
        strengths.append("IT・技術領域への理解があります。")
    if "顧客対応" in extracted_skills or "コミュニケーション" in extracted_skills:
        strengths.append("顧客対応や関係構築の土台があります。")
    if management_experience or "マネジメント" in extracted_skills:
        strengths.append("小規模でもリードや管理の視点を持っています。")

    suitable_roles = []
    if "不動産営業" in experienced_roles:
        suitable_roles.extend(["不動産営業", "法人営業", "カスタマーサクセス"])
    if "営業" in experienced_roles and "IT・Web" in experienced_industries:
        suitable_roles.extend(["IT営業", "プリセールス", "カスタマーサクセス"])
    if "インフラエンジニア" in experienced_roles:
        suitable_roles.extend(["インフラエンジニア", "社内SE", "テクニカルサポート"])
    if not suitable_roles:
        suitable_roles.extend(experienced_roles[:3])

    caution_points = []
    if "不動産営業" in experienced_roles and "インフラエンジニア" in experienced_roles:
        caution_points.append("営業系とIT系の両方の経験があるため、現在どちらを優先したいかを明確にすると提案精度が上がります。")
    if years_of_experience and isinstance(years_of_experience, (int, float)) and years_of_experience < 3:
        caution_points.append("実務経験年数がまだ短めなため、即戦力前提の求人には一部ギャップが出る可能性があります。")

    reality_check = "現時点の経験は複数方向に広がりがあるため、希望条件を絞るほど提案の精度が上がります。"

    return {
        "experienced_roles": experienced_roles,
        "experienced_industries": experienced_industries,
        "transferable_skills": extracted_skills,
        "strengths": strengths[:6],
        "suitable_roles": list(dict.fromkeys(suitable_roles))[:6],
        "caution_points": caution_points[:5],
        "reality_check": reality_check,
    }


def build_summary_prompt(rule_based: dict[str, Any], profile_summary: dict[str, Any]) -> str:
    return f"""
あなたは就職・転職支援AIエージェントの文章整形担当です。
以下の構造化結果をもとに、自然な日本語だけで短くまとめてください。

重要:
- 必ずJSONのみ返してください
- 日本語のみ
- 英語禁止
- 事実を追加しない
- summaryは2〜3文
- caution_pointsは自然な日本語で整形して返してください
- strengths, suitable_roles, transferable_skills は入力の意味を変えずに自然な表現へ整えてください

返却JSON:
{{
  "strengths": ["..."],
  "transferable_skills": ["..."],
  "suitable_roles": ["..."],
  "caution_points": ["..."],
  "reality_check": "...",
  "summary": "..."
}}

入力:
{json.dumps(rule_based, ensure_ascii=False)}
""".strip()


async def call_ollama(prompt: str) -> dict[str, Any]:
    base_url = os.getenv("OLLAMA_BASE_URL", "http://host.docker.internal:11434")
    model = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
    }

    async with httpx.AsyncClient(timeout=180.0) as client:
        response = await client.post(f"{base_url}/api/generate", json=payload)
        response.raise_for_status()
        data = response.json()

    return safe_parse_json(data.get("response", ""))


def merge_rule_and_ai(rule_based: dict[str, Any], ai_result: dict[str, Any]) -> dict[str, Any]:
    strengths = normalize_list(ai_result.get("strengths") or rule_based.get("strengths"), 6)
    transferable_skills = normalize_list(ai_result.get("transferable_skills") or rule_based.get("transferable_skills"), 8)
    suitable_roles = normalize_list(ai_result.get("suitable_roles") or rule_based.get("suitable_roles"), 6)
    caution_points = normalize_list(ai_result.get("caution_points") or rule_based.get("caution_points"), 5)

    reality_check = to_japanese_text(str(ai_result.get("reality_check") or rule_based.get("reality_check") or "")).strip()
    summary = to_japanese_text(str(ai_result.get("summary") or "")).strip()

    if not summary:
        roles = "・".join(rule_based.get("experienced_roles", [])[:2]) or "これまでの経験"
        summary = f"{roles}を中心とした経験があり、近い職種への展開が考えやすい状態です。"

    return {
        "experienced_roles": rule_based.get("experienced_roles", []),
        "experienced_industries": rule_based.get("experienced_industries", []),
        "transferable_skills": transferable_skills,
        "strengths": strengths,
        "suitable_roles": suitable_roles,
        "caution_points": caution_points,
        "reality_check": reality_check,
        "summary": summary,
    }


async def analyze_profile_with_ai(profile_summary: dict[str, Any]) -> dict[str, Any]:
    rule_based = build_rule_based_profile(profile_summary)

    try:
        prompt = build_summary_prompt(rule_based, profile_summary)
        ai_result = await call_ollama(prompt)
        merged = merge_rule_and_ai(rule_based, ai_result)
        merged["provider"] = "ollama"
        return merged
    except Exception as e:
        fallback = dict(rule_based)
        fallback["summary"] = "プロフィール情報をもとに、これまでの経験の方向性と相性がありそうな職種を整理しました。"
        fallback["provider"] = f"fallback:{e}"
        return fallback


async def generate_and_save_profile_analysis(session: Session, user_id: int) -> dict[str, Any]:
    preference = get_preference(session, user_id)
    if not preference:
        raise ValueError("希望条件・プロフィールが未登録です。")

    profile_summary = preference.profile_summary or {}
    if not profile_summary:
        raise ValueError("プロフィール情報が空です。")

    analysis = await analyze_profile_with_ai(profile_summary)

    updated_profile_summary = dict(profile_summary)
    updated_profile_summary["ai_analysis"] = analysis
    preference.profile_summary = updated_profile_summary

    session.add(preference)
    session.commit()
    session.refresh(preference)

    return analysis
