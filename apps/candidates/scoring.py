"""
ATS Scoring Engine — weights are read from JobAISettings per job.
"""


def _fuzzy_match(skill: str, skill_list: list, threshold: int = 80) -> bool:
    skill_lower = skill.lower().strip()
    for s in skill_list:
        if skill_lower == s.lower().strip():
            return True
        try:
            from rapidfuzz import fuzz
            if fuzz.ratio(skill_lower, s.lower().strip()) >= threshold:
                return True
        except ImportError:
            if skill_lower in s.lower() or s.lower() in skill_lower:
                return True
    return False


def score_candidate(parsed: dict, ai_settings) -> dict:
    """
    parsed: dict from ParsedResume fields
    ai_settings: JobAISettings instance
    Returns scoring dict.
    """
    required = [s.lower() for s in (ai_settings.required_skills or [])]
    bonus = [s.lower() for s in (ai_settings.bonus_skills or [])]
    candidate_skills = parsed.get("skills", [])

    # Skills scoring
    matched = [s for s in required if _fuzzy_match(s, candidate_skills)]
    missing = [s for s in required if not _fuzzy_match(s, candidate_skills)]
    matched_bonus = [s for s in bonus if _fuzzy_match(s, candidate_skills)]

    if required:
        skills_raw = (len(matched) / len(required)) * 100
    else:
        skills_raw = 75  # no required skills = neutral score

    bonus_points = min(10, len(matched_bonus) * 3)
    skills_score = min(100, int(skills_raw + bonus_points))

    # Experience scoring
    exp_years = parsed.get("experience_years") or 0
    level = getattr(ai_settings.job, "experience_level", "mid")
    exp_map = {"entry": 1, "mid": 3, "senior": 5, "lead": 8, "executive": 12}
    target = exp_map.get(level, 3)
    if exp_years >= target:
        experience_score = 100
    elif exp_years >= target * 0.7:
        experience_score = 80
    elif exp_years >= target * 0.5:
        experience_score = 60
    else:
        experience_score = max(20, int((exp_years / max(target, 1)) * 100))

    # Education scoring
    education = parsed.get("education", [])
    edu_score_map = {"phd": 100, "doctorate": 100, "master": 85, "mba": 85,
                     "bachelor": 70, "associate": 55}
    edu_score = 50
    for edu in education:
        degree = (edu.get("degree") or "").lower()
        for key, val in edu_score_map.items():
            if key in degree:
                edu_score = max(edu_score, val)
                break
    education_score = edu_score

    # Weighted final
    sw = ai_settings.skills_weight / 100
    ew = ai_settings.experience_weight / 100
    edw = ai_settings.education_weight / 100
    final = int(skills_score * sw + experience_score * ew + education_score * edw)
    final = min(100, max(0, final))

    return {
        "skills_score": skills_score,
        "experience_score": experience_score,
        "education_score": education_score,
        "final_score": final,
        "skills_matched": matched,
        "skills_missing": missing,
        "skills_bonus": matched_bonus,
    }
