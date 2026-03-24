from sqlmodel import Session, delete, select

from app.models.diagnosis import DiagnosisScore
from app.models.job import Job, JobDuplicate
from app.models.preference import UserPreference
from app.seed.sample_jobs import SAMPLE_JOBS


AXIS_TO_JOB_FEATURE = {
    "challenge_stability": "challenge_score",
    "autonomy_rule": "autonomy_score",
    "solo_collab": "collaboration_score",
    "content_environment": "environment_score",
    "specialist_generalist": "specialization_score",
    "reward_meaning": "meaning_score",
}

AXIS_REASON_LABELS = {
    "challenge_stability": {
        "match": "挑戦や変化を求める傾向と、この求人の成長機会の大きさが比較的合っています。",
        "reverse": "安定性を重視する傾向と、この求人の安定寄りな性質が比較的合っています。",
    },
    "autonomy_rule": {
        "match": "裁量を持って進めたい傾向と、業務の自由度が比較的合っています。",
        "reverse": "進め方の明確さを重視する傾向と、業務ルールの明確さが比較的合っています。",
    },
    "solo_collab": {
        "match": "協働しながら進める傾向と、チーム連携の多さが比較的合っています。",
        "reverse": "一人で集中しやすい働き方の傾向と、個人で進めやすい側面が比較的合っています。",
    },
    "content_environment": {
        "match": "職場環境や人との相性を重視する傾向と、環境面の相性が比較的合っています。",
        "reverse": "仕事内容そのものを重視する傾向と、業務内容中心の魅力が比較的合っています。",
    },
    "specialist_generalist": {
        "match": "幅広い経験を積みたい傾向と、業務領域の広さが比較的合っています。",
        "reverse": "専門性を深めたい傾向と、専門性を活かしやすい点が比較的合っています。",
    },
    "reward_meaning": {
        "match": "納得感や意味を重視する傾向と、仕事の意義を感じやすい点が比較的合っています。",
        "reverse": "条件面を重視する傾向と、報酬面の条件が比較的合っています。",
    },
}

GENERAL_WORK_TAGS = [
    "営業", "提案", "接客", "販売", "事務", "経理", "人事", "採用", "企画", "広報",
    "マーケティング", "分析", "マネジメント", "リーダー", "調整", "顧客対応",
    "資料作成", "Excel", "PowerPoint", "コミュニケーション", "折衝",
    "Python", "Java", "AWS", "Docker", "バックエンド", "フロントエンド",
    "インフラ", "LLM", "生成AI", "開発", "設計", "運用", "保守", "不動産",
    "カスタマーサクセス", "プリセールス", "社内SE", "ネットワーク"
]


def seed_sample_jobs(session: Session):
    session.exec(delete(JobDuplicate))
    session.exec(delete(Job))
    session.commit()

    created = []
    for item in SAMPLE_JOBS:
        job = Job(**item)
        session.add(job)
        created.append(job)

    session.commit()

    for job in created:
        session.refresh(job)

    return created


def list_jobs(session: Session):
    statement = (
        select(Job)
        .where(Job.is_active == True)  # noqa: E712
        .where(~Job.source_site.startswith("sample"))
        .order_by(Job.id)
    )
    return session.exec(statement).all()


def get_job(session: Session, job_id: int):
    statement = select(Job).where(Job.id == job_id)
    return session.exec(statement).first()


def get_user_scores_map(session: Session, user_id: int):
    statement = select(DiagnosisScore).where(DiagnosisScore.user_id == user_id)
    scores = session.exec(statement).all()
    return {item.axis_key: item.score for item in scores}


def get_user_preference(session: Session, user_id: int):
    statement = select(UserPreference).where(UserPreference.user_id == user_id)
    return session.exec(statement).first()


def get_duplicate_map(session: Session):
    rows = session.exec(
        select(JobDuplicate).where(JobDuplicate.duplicate_status == "duplicate")
    ).all()

    job_to_group = {}
    group_to_job_ids = {}

    for row in rows:
        if row.duplicate_group_id:
            job_to_group[row.job_id] = row.duplicate_group_id
            group_to_job_ids.setdefault(row.duplicate_group_id, []).append(row.job_id)

    return job_to_group, group_to_job_ids


def build_feature_summary(job: Job):
    features = job.job_features or {}
    summary = []
    suitable_for = []
    cautions = []

    challenge = features.get("challenge_score", 0)
    autonomy = features.get("autonomy_score", 0)
    collaboration = features.get("collaboration_score", 0)
    environment = features.get("environment_score", 0)
    specialization = features.get("specialization_score", 0)
    meaning = features.get("meaning_score", 0)
    remote = features.get("remote_score", 0)
    stability = features.get("stability_score", 0)

    if challenge >= 60:
        summary.append("新しい挑戦や成長機会を得やすい求人です。")
    elif challenge <= -20:
        summary.append("大きな変化よりも、比較的安定した働き方をしやすい求人です。")

    if autonomy >= 60:
        summary.append("進め方に一定の裁量を持ちやすい傾向があります。")
    elif autonomy <= -20:
        summary.append("進め方や役割分担が比較的明確な傾向があります。")

    if collaboration >= 60:
        summary.append("周囲と連携しながら進める場面が多そうです。")
    elif collaboration <= -20:
        summary.append("個人で集中して取り組める要素もありそうです。")

    if environment >= 60:
        summary.append("働く環境や人との相性が重要になりやすい求人です。")
    elif environment <= -20:
        summary.append("環境面よりも、業務内容そのものの比重が大きい求人です。")

    if specialization <= -40:
        summary.append("専門性を深めやすい側面があります。")
    elif specialization >= 40:
        summary.append("幅広い経験を積みやすい側面があります。")

    if remote >= 60:
        summary.append("柔軟な働き方と相性が良さそうです。")
    elif remote <= 20:
        cautions.append("リモート前提では考えにくい可能性があります。")

    if stability >= 70:
        suitable_for.append("安定感のある環境を重視したい人")
    if challenge >= 70:
        suitable_for.append("新しい挑戦や成長機会を求める人")
    if autonomy >= 70:
        suitable_for.append("裁量を持って進めたい人")
    if collaboration >= 70:
        suitable_for.append("チームで連携しながら成果を出したい人")
    if specialization <= -50:
        suitable_for.append("専門性を深めていきたい人")
    if specialization >= 50:
        suitable_for.append("幅広い役割や経験を積みたい人")
    if meaning >= 50:
        suitable_for.append("仕事への納得感や意義を大切にしたい人")

    if challenge >= 75 and stability <= 40:
        cautions.append("変化が大きく、安定性を重視する人には合わない可能性があります。")
    if collaboration >= 75:
        cautions.append("個人で黙々と進めたい人にはやや疲れやすい可能性があります。")
    if specialization >= 60:
        cautions.append("一つの専門性を深めたい人には少し広すぎる可能性があります。")

    return {
        "summary": summary[:4],
        "suitable_for": suitable_for[:4],
        "cautions": cautions[:3],
    }


def extract_general_tags(text: str) -> list[str]:
    found = []
    lower_text = (text or "").lower()

    for tag in GENERAL_WORK_TAGS:
        if tag.lower() in lower_text and tag not in found:
            found.append(tag)

    return found


def evaluate_eligibility(job: Job, preference: UserPreference | None):
    if not preference:
        return {
            "label": "判定材料不足",
            "score": 0,
            "reasons": [],
        }

    profile = preference.profile_summary or {}
    current_role = (profile.get("current_role") or "").strip()
    work_history = (profile.get("work_history") or "").strip()
    skills = profile.get("skills") or []
    years_of_experience = profile.get("years_of_experience")
    education = (profile.get("education") or "").strip()
    management_experience = bool(profile.get("management_experience"))

    job_text = " ".join(
        [
            job.job_title_normalized or "",
            job.description_raw or "",
            job.description_summary or "",
            job.requirements or "",
            job.benefits or "",
        ]
    )

    score = 0
    reasons = []

    if current_role and current_role.lower() in job_text.lower():
        score += 25
        reasons.append("現在の職種・役割と求人内容のつながりが比較的強いです。")

    matched_skills = []
    for skill in skills:
        if skill and skill.lower() in job_text.lower():
            matched_skills.append(skill)

    if matched_skills:
        score += min(30, 8 * len(matched_skills))
        reasons.append(f"得意領域や保有スキル（{', '.join(matched_skills[:3])}）が求人内容と重なっています。")

    profile_tags = extract_general_tags(" ".join([current_role, work_history, " ".join(skills)]))
    job_tags = extract_general_tags(job_text)
    common_tags = [tag for tag in profile_tags if tag in job_tags]

    if common_tags:
        score += min(25, 6 * len(common_tags))
        reasons.append(f"これまでの経験の方向性（{', '.join(common_tags[:3])}）が求人と近いです。")

    if years_of_experience is not None:
        try:
            years = float(years_of_experience)
        except Exception:
            years = None

        if years is not None:
            if years >= 5:
                score += 20
                reasons.append("実務経験年数から見て、応募しやすい可能性があります。")
            elif years >= 2:
                score += 12
                reasons.append("一定の実務経験があり、求人との接点を作りやすそうです。")
            elif years >= 1:
                score += 6
                reasons.append("基礎的な実務経験があり、今後の広がりを考えやすいです。")

    if education:
        score += 4
        reasons.append("学歴情報をもとに条件との比較がしやすい状態です。")

    if management_experience and any(keyword in job_text for keyword in ["リーダー", "マネジメント", "管理"]):
        score += 12
        reasons.append("マネジメント経験が、この求人の役割と重なる可能性があります。")

    if score >= 65:
        label = "応募しやすい"
    elif score >= 35:
        label = "一部ギャップあり"
    else:
        label = "中長期候補"

    return {
        "label": label,
        "score": score,
        "reasons": reasons[:3],
    }


def compute_condition_flags(job: Job, preference: UserPreference | None):
    if not preference:
        return {
            "job_type_match": False,
            "industry_match": False,
            "location_match": False,
            "employment_match": False,
        }

    desired_job_types = preference.desired_job_types.get("items", [])
    desired_industries = preference.desired_industries.get("items", [])
    desired_locations = preference.desired_locations.get("items", [])
    desired_employment_types = preference.desired_employment_types.get("items", [])

    searchable_text = " ".join([
        job.job_title_normalized or "",
        job.description_raw or "",
        job.description_summary or "",
        job.benefits or "",
    ])
    location_text = job.location_raw or ""
    employment_text = job.employment_type or ""

    return {
        "job_type_match": any(item and item in searchable_text for item in desired_job_types) if desired_job_types else True,
        "industry_match": any(item and item in searchable_text for item in desired_industries) if desired_industries else True,
        "location_match": any(item and item in location_text for item in desired_locations) if desired_locations else True,
        "employment_match": any(item and item == employment_text for item in desired_employment_types) if desired_employment_types else True,
    }


def score_job_for_user(job: Job, user_scores: dict, preference: UserPreference | None):
    total = 0
    reasons = []
    warnings = []

    features = job.job_features or {}

    for axis_key, feature_key in AXIS_TO_JOB_FEATURE.items():
        user_score = user_scores.get(axis_key)
        job_score = features.get(feature_key)

        if user_score is None or job_score is None:
            continue

        diff = abs(user_score - job_score)
        axis_point = max(0, 30 - (diff / 5))
        total += axis_point

        if diff <= 25:
            if user_score >= 0:
                reasons.append(AXIS_REASON_LABELS[axis_key]["match"])
            else:
                reasons.append(AXIS_REASON_LABELS[axis_key]["reverse"])

    ai_analysis = {}
    condition_flags = {
        "job_type_match": False,
        "industry_match": False,
        "location_match": False,
        "employment_match": False,
    }

    if preference:
        work_style = preference.work_style or {}
        must_have = preference.must_have_conditions or {}
        avoid = preference.avoid_conditions or {}
        weights = preference.priority_weights or {}
        profile_summary = preference.profile_summary or {}
        ai_analysis = profile_summary.get("ai_analysis") or {}
        suitable_roles = ai_analysis.get("suitable_roles", [])
        transferable_skills = ai_analysis.get("transferable_skills", [])

        condition_flags = compute_condition_flags(job, preference)

        if condition_flags["job_type_match"]:
            total += 28
            reasons.append("希望している職種方向に比較的近い求人です。")

        if condition_flags["industry_match"]:
            total += 18
            reasons.append("希望している業界との関連が見られます。")

        if condition_flags["location_match"]:
            total += 10
            reasons.append("希望勤務地と合いやすいです。")

        if condition_flags["employment_match"]:
            total += 8
            reasons.append("希望する雇用形態に合っています。")

        min_salary = must_have.get("min_salary")
        if min_salary:
            threshold = min_salary * 10000
            if job.salary_max and job.salary_max >= threshold:
                total += 10 + int(weights.get("salary", 3))
                reasons.append("希望している年収条件に比較的合いやすいです。")
            else:
                warnings.append("希望年収を満たさない可能性があります。")

        remote_preferred = work_style.get("remote")
        if remote_preferred:
            remote_score = features.get("remote_score", 0)
            if remote_score >= 60:
                total += 8
                reasons.append("働き方の希望に比較的合いやすいです。")

        if avoid.get("full_onsite_only"):
            remote_score = features.get("remote_score", 0)
            if remote_score <= 20:
                total -= 20
                warnings.append("出社前提の働き方に寄っている可能性があります。")

        searchable_text = " ".join([
            job.job_title_normalized or "",
            job.description_raw or "",
            job.description_summary or "",
        ])

        for role in suitable_roles:
            if role and role in searchable_text:
                total += 10
                reasons.append("AI分析では、これまでの経験からこの方向の職種とも相性が見込まれています。")
                break

        for skill in transferable_skills:
            if skill and skill in searchable_text:
                total += 6
                reasons.append(f"AI分析で整理した強み（{skill}）を活かしやすい可能性があります。")
                break

    eligibility = evaluate_eligibility(job, preference)

    if eligibility["label"] == "応募しやすい":
        total += 18
    elif eligibility["label"] == "一部ギャップあり":
        total += 6
        warnings.append("応募条件には一部ギャップがある可能性があります。")
    elif eligibility["label"] == "中長期候補":
        warnings.append("現時点では中長期的な候補として見るのが良さそうです。")

    if ai_analysis.get("reality_check") and not condition_flags["job_type_match"]:
        warnings.append("希望職種とは少しずれますが、経験の活かし方次第で参考になる可能性があります。")

    return {
        "score": round(total, 1),
        "reasons": list(dict.fromkeys(reasons))[:5],
        "warnings": list(dict.fromkeys(warnings))[:4],
        "eligibility": eligibility,
        "condition_flags": condition_flags,
    }


def recommend_jobs(session: Session, user_id: int):
    jobs = list_jobs(session)
    user_scores = get_user_scores_map(session, user_id)
    preference = get_user_preference(session, user_id)
    job_to_group, group_to_job_ids = get_duplicate_map(session)

    scored_items = []
    for job in jobs:
        result = score_job_for_user(job, user_scores, preference)
        duplicate_group_id = job_to_group.get(job.id)
        duplicate_count = len(group_to_job_ids.get(duplicate_group_id, [])) if duplicate_group_id else 0
        flags = result["condition_flags"]

        if flags["job_type_match"] and flags["industry_match"]:
            recommendation_bucket = "primary"
        elif flags["job_type_match"] and result["eligibility"]["label"] != "応募しやすい":
            recommendation_bucket = "gap"
        else:
            recommendation_bucket = "reference"

        scored_items.append({
            "job_id": job.id,
            "job_title": job.job_title_normalized,
            "company_name": job.company_name_raw,
            "source_site": job.source_site,
            "salary_text": job.salary_text,
            "location": job.location_raw,
            "employment_type": job.employment_type,
            "score": result["score"],
            "reasons": result["reasons"],
            "warnings": result["warnings"],
            "url": job.url,
            "duplicate_group_id": duplicate_group_id,
            "duplicate_count": duplicate_count,
            "eligibility_label": result["eligibility"]["label"],
            "eligibility_reasons": result["eligibility"]["reasons"],
            "strong_condition_match": bool(flags["job_type_match"] and flags["industry_match"]),
            "recommendation_bucket": recommendation_bucket,
        })

    scored_items.sort(key=lambda x: x["score"], reverse=True)

    filtered = []
    seen_groups = set()

    for item in scored_items:
        group_id = item["duplicate_group_id"]
        if group_id:
            if group_id in seen_groups:
                continue
            seen_groups.add(group_id)
        filtered.append(item)

    return filtered
