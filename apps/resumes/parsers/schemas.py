"""
Pydantic schemas used by the Groq LLM extractor.
CoreResumeSchema covers the always-indexed fields.
The full dynamic JSON is extracted separately via JSON mode.
"""
from typing import Optional
from pydantic import BaseModel, Field


class CoreResumeSchema(BaseModel):
    """
    Core fields that are always extracted and stored as indexed DB columns.
    Used with LangChain with_structured_output() for reliable extraction.
    """
    full_name: Optional[str] = Field(None, description="Full name of the candidate")
    email: Optional[str] = Field(None, description="Primary email address")
    phone: Optional[str] = Field(None, description="Primary phone number")
    experience_years: Optional[float] = Field(
        None, description="Total years of professional work experience as a number"
    )
