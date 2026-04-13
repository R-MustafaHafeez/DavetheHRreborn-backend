from celery import shared_task


@shared_task(bind=True, max_retries=3)
def create_candidate_from_resume(self, resume_id: str):
    """After resume is parsed, create Candidate + run ATS score."""
    try:
        from apps.resumes.models import Resume, ParsedResume
        from .models import Candidate, ATSScoreDetail
        from apps.jobs.models import JobAISettings
        from .scoring import score_candidate

        resume = Resume.objects.get(id=resume_id)
        try:
            parsed = resume.parsed
        except ParsedResume.DoesNotExist:
            return

        # Get or create candidate
        candidate, created = Candidate.objects.get_or_create(
            resume_id=resume.id,
            job_id=resume.job_id,
            defaults={
                "full_name": parsed.full_name or "Unknown",
                "email": parsed.email or "",
                "phone": parsed.phone,
                "linkedin_url": parsed.linkedin_url,
                "location": parsed.location,
                "skills": parsed.skills,
                "experience_years": parsed.experience_years,
                "education": parsed.education,
                "work_history": parsed.work_history,
                "status": "analyzing",
            }
        )

        if not created:
            candidate.status = "analyzing"
            candidate.save(update_fields=["status"])

        # Score
        try:
            ai_settings = JobAISettings.objects.get(job_id=resume.job_id)
        except JobAISettings.DoesNotExist:
            candidate.status = "new"
            candidate.save(update_fields=["status"])
            return

        parsed_dict = {
            "skills": parsed.skills,
            "experience_years": parsed.experience_years,
            "education": parsed.education,
        }
        scores = score_candidate(parsed_dict, ai_settings)

        ATSScoreDetail.objects.update_or_create(
            candidate=candidate,
            defaults=scores
        )

        candidate.ats_score = scores["final_score"]
        if ai_settings.auto_shortlist:
            if scores["final_score"] >= ai_settings.ats_threshold:
                candidate.status = "shortlisted"
            else:
                candidate.status = "rejected"
        else:
            candidate.status = "new"
        candidate.save()

    except Exception as exc:
        raise self.retry(exc=exc, countdown=30)


@shared_task
def score_candidate_task(candidate_id: str):
    """Manually re-score an existing candidate."""
    from .models import Candidate, ATSScoreDetail
    from apps.resumes.models import ParsedResume
    from apps.jobs.models import JobAISettings
    from .scoring import score_candidate

    candidate = Candidate.objects.get(id=candidate_id)
    candidate.status = "analyzing"
    candidate.save(update_fields=["status"])

    try:
        parsed = ParsedResume.objects.get(resume_id=candidate.resume_id)
        ai_settings = JobAISettings.objects.get(job_id=candidate.job_id)
    except Exception:
        candidate.status = "new"
        candidate.save(update_fields=["status"])
        return

    parsed_dict = {
        "skills": parsed.skills,
        "experience_years": parsed.experience_years,
        "education": parsed.education,
    }
    scores = score_candidate(parsed_dict, ai_settings)
    ATSScoreDetail.objects.update_or_create(candidate=candidate, defaults=scores)

    candidate.ats_score = scores["final_score"]
    if ai_settings.auto_shortlist:
        candidate.status = "shortlisted" if scores["final_score"] >= ai_settings.ats_threshold else "rejected"
    else:
        candidate.status = "new"
    candidate.save()
