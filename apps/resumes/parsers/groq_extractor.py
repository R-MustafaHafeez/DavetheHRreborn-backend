"""
Single-call resume extraction using Groq (llama-4-scout) via LangChain.

One JSON-mode call extracts ALL resume data in one shot.
Core fields (full_name, email, phone, experience_years) are separated from
the remaining dynamic sections programmatically — no second API call needed.

Returns:
    {
        "full_name":        str | None,
        "email":            str | None,
        "phone":            str | None,
        "experience_years": float | None,
        "parsed_data":      dict,   # all dynamic sections (skills, education, etc.)
        "raw_response":     str,    # raw LLM output for debugging
    }
"""
import json
import logging
import re

from django.conf import settings

logger = logging.getLogger(__name__)

# Core fields we hoist out of parsed_data into indexed DB columns.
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
    Main entry point.  Falls back to empty defaults if GROQ_API_KEY is missing.
    """
    api_key = getattr(settings, "GROQ_API_KEY", "")
    if not api_key:
        logger.warning("GROQ_API_KEY not set — skipping Groq extraction")
        return _empty_result()

    # Safety truncation — llama-4-scout has a large context but be conservative
    text = raw_text[:12_000]

    try:
        from langchain_groq import ChatGroq
        from langchain_core.prompts import ChatPromptTemplate

        llm = ChatGroq(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            temperature=0.0,
            api_key=api_key,
        ).bind(response_format={"type": "json_object"})

        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are an expert resume parser. Always respond with valid JSON only."),
            ("human", _PROMPT),
        ])

        response = (prompt | llm).invoke({"text": text})
        raw = response.content.strip()

        # Strip markdown fences in case the model ignores the instruction
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw.rstrip())

        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("Groq returned non-JSON output — returning empty result")
            return _empty_result(raw_response=raw)

        return _split_result(data, raw_response=raw)

    except Exception as exc:
        logger.error("Groq extraction failed: %s", exc, exc_info=True)
        return _empty_result()


# ─── Internal helpers ──────────────────────────────────────────────────────────

def _split_result(data: dict, raw_response: str = "") -> dict:
    """
    Separate the four core indexed fields from the rest of the JSON blob.
    Everything that isn't a core field lands in parsed_data.
    """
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
