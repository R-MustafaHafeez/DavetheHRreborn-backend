"""
Fallback resume extraction using Google Gemini (gemini-1.5-flash).

Matches the exact return shape of groq_extractor.extract_structured_data so
tasks.py can call either extractor interchangeably.

Returns:
    {
        "full_name":        str | None,
        "email":            str | None,
        "phone":            str | None,
        "experience_years": float | None,
        "parsed_data":      dict,   # all dynamic sections
        "raw_response":     str,    # raw LLM output for debugging
    }
"""
import json
import logging
import re

from django.conf import settings

logger = logging.getLogger(__name__)

_CORE_KEYS = {"full_name", "email", "phone", "experience_years"}

_PROMPT = """\
You are an expert resume parser. Extract ALL information from the resume text below \
into a single JSON object.

Required top-level keys (always include, use null if not found):
  full_name        — string, candidate's full name
  email            — string, primary e-mail address
  phone            — string, primary phone number
  experience_years — number, total years of professional experience (null if unknown)

Then include every other section you find, for example:
  summary, skills, work_experience, education, certifications, projects,
  publications, awards, volunteer_work, languages, interests, references

Rules:
- Return ONLY valid JSON. No markdown fences. No explanation.
- Use snake_case for all keys.
- Arrays of objects must have consistent keys within the array.
- Omit a key entirely rather than setting it to an empty string or empty list.
- Be thorough — capture every detail visible in the resume.

Resume text:
{text}
"""


def extract_structured_data(raw_text: str) -> dict:
    """
    Main entry point.  Falls back to empty defaults if GEMINI_API_KEY is missing.
    """
    api_key = getattr(settings, "GEMINI_API_KEY", "")
    if not api_key:
        logger.warning("GEMINI_API_KEY not set — skipping Gemini extraction")
        return _empty_result()

    text = raw_text[:10_000]   # Gemini-1.5-flash has large context; stay conservative

    try:
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(
            "gemini-1.5-flash",
            generation_config={"response_mime_type": "application/json"},
        )
        response = model.generate_content(_PROMPT.format(text=text))
        raw = response.text.strip()

        # Strip markdown fences defensively
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw.rstrip())

        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("Gemini returned non-JSON output — returning empty result")
            return _empty_result(raw_response=raw)

        return _split_result(data, raw_response=raw)

    except Exception as exc:
        logger.error("Gemini extraction failed: %s", exc, exc_info=True)
        return _empty_result()


# ─── Internal helpers ──────────────────────────────────────────────────────────

def _split_result(data: dict, raw_response: str = "") -> dict:
    experience_raw = data.get("experience_years")
    try:
        experience_years = float(experience_raw) if experience_raw is not None else None
    except (TypeError, ValueError):
        experience_years = None

    parsed_data = {k: v for k, v in data.items() if k not in _CORE_KEYS}

    return {
        "full_name":        data.get("full_name") or None,
        "email":            data.get("email") or None,
        "phone":            data.get("phone") or None,
        "experience_years": experience_years,
        "parsed_data":      parsed_data,
        "raw_response":     raw_response,
    }


def _empty_result(raw_response: str = "") -> dict:
    return {
        "full_name":        None,
        "email":            None,
        "phone":            None,
        "experience_years": None,
        "parsed_data":      {},
        "raw_response":     raw_response,
    }
