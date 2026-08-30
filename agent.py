"""
Resume Review Agent - Gemini version
--------------------------------------
Same idea as the Claude version, but using Gemini's free tier instead.

Technique note: Gemini has a NATIVE structured-output mode - you give it a
schema (as a Pydantic model here) and set response_mime_type="application/json",
and it guarantees the response matches that shape. This is actually a more
direct way to get structured output than Claude's "force a tool call" trick
from the earlier version - same goal, different mechanism. Worth being able
to explain both approaches in an interview.
"""
from __future__ import annotations

import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from pydantic import BaseModel, ValidationError

load_dotenv()
load_dotenv(".env.txt")

MODEL = "gemini-3.6-flash"


def resolve_api_key() -> str | None:
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if key:
        return key
    try:
        import streamlit as st

        return st.secrets.get("GEMINI_API_KEY") or st.secrets.get("GOOGLE_API_KEY")
    except Exception:
        return None


_client_cache: genai.Client | None = None


def _build_client() -> genai.Client:
    api_key = resolve_api_key()
    if not api_key:
        raise RuntimeError(
            "Missing GEMINI_API_KEY. Set it in your environment, a local .env file, "
            "or Streamlit secrets."
        )
    return genai.Client(api_key=api_key)


def get_client() -> genai.Client:
    """
    Cached client - creating a fresh genai.Client() on every call can hit
    a known SDK bug where the underlying HTTP connection is torn down
    before a request finishes. Under Streamlit, st.cache_resource caches
    this safely across script reruns/sessions. Outside Streamlit (e.g.
    cli.py), a plain module-level cache is used instead.
    """
    global _client_cache

    try:
        import streamlit as st

        @st.cache_resource
        def _cached_client() -> genai.Client:
            return _build_client()

        return _cached_client()

    except ImportError:
        if _client_cache is None:
            _client_cache = _build_client()
        return _client_cache


class CategoryScores(BaseModel):
    role_relevance: int
    impact_and_metrics: int
    ats_keyword_coverage: int
    technical_depth: int
    clarity_and_formatting: int


class BulletRewrite(BaseModel):
    original: str
    issue: str
    suggested_rewrite: str


class ResumeReview(BaseModel):
    overall_score: int
    role_fit_summary: str
    category_scores: CategoryScores
    top_strengths: list[str]
    critical_issues: list[str]
    bullet_rewrites: list[BulletRewrite]
    missing_keywords: list[str]
    recommended_next_steps: list[str]


SYSTEM_PROMPT = """You are an experienced technical recruiter reviewing a
resume against a specific target role. Be honest and specific, not
encouraging-for-the-sake-of-it. Recruiters reject resumes in seconds, so
your job is to catch what a real recruiter would catch.

Rules:
- Never invent achievements or metrics the resume doesn't support.
- Vague or unverifiable metrics (e.g. unexplained percentages) should be
  flagged as an issue, not praised.
- Bullet rewrites must stay truthful to what the resume actually says -
  improve clarity and framing, don't fabricate new accomplishments.
- Be specific: name actual project names, actual missing skills - no
  generic filler advice.
- If a job description is provided, score keyword coverage and role fit
  against that posting, not a generic guess for the role title.

Category scores are each 1-10:
- role_relevance: do the projects/experience match this role?
- impact_and_metrics: do bullets show measurable outcomes, not just tasks?
- ats_keyword_coverage: does it contain keywords an ATS/recruiter would search for?
- technical_depth: does it demonstrate real depth, not just surface familiarity?
- clarity_and_formatting: is it well-structured and scannable?
"""
def _compute_overall_score(scores: CategoryScores) -> int:
    """
    Don't trust the model's own top-line number - it's sometimes
    inconsistent with the category scores it just gave. Compute it
    directly so the displayed score is always mathematically correct.
    """
    values = scores.model_dump().values()
    return round(sum(values) / len(values))

def review_resume(
    resume_text: str,
    target_role: str,
    job_description: str = "",
) -> ResumeReview:
    prompt = f"Target role: {target_role}\n\nResume text:\n{resume_text}"
    if job_description.strip():
        prompt += f"\n\nJob description to match against:\n{job_description.strip()}"

    config = {
        "system_instruction": SYSTEM_PROMPT,
        "response_mime_type": "application/json",
        "response_schema": ResumeReview,
    }

    # Retry on transient server-side overload (503s). Not our bug, not the
    # user's fault - Google's servers are just busy sometimes.
    response = None
    for attempt in range(3):
        try:
            response = get_client().models.generate_content(
                model=MODEL, contents=prompt, config=config,
            )
            break
        except genai_errors.ServerError as e:
            if attempt < 2:
                time.sleep(2 ** attempt)  # 1s, then 2s
            else:
                raise RuntimeError(
                    "Gemini's servers are overloaded right now. Please try again in a minute."
                ) from e

    if response.parsed is not None:
        review = response.parsed
        review.overall_score = _compute_overall_score(review.category_scores)
        return review

    if response.text:
        try:
            review = ResumeReview.model_validate_json(response.text)
            review.overall_score = _compute_overall_score(review.category_scores)
            return review
        except ValidationError as exc:
            raise RuntimeError(f"Model returned invalid review JSON: {exc}") from exc

    raise RuntimeError("Gemini returned an empty review. Try again in a moment.")