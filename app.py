"""
Run locally:  streamlit run app.py
Deploy:       Streamlit Community Cloud with this file as the entrypoint
"""
from __future__ import annotations

import json
import os
import tempfile

import streamlit as st

from agent import resolve_api_key, review_resume
from pdf_reader import extract_resume_text

st.set_page_config(
    page_title="Resume Review Agent",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .block-container { padding-top: 1.6rem; max-width: 1180px; }
      .hero-kicker { color: #5b6b8c; font-size: 0.85rem; letter-spacing: 0.08em; text-transform: uppercase; }
      .hero-title { font-size: 2.15rem; font-weight: 700; margin: 0.15rem 0 0.4rem; }
      .hero-sub { color: #445068; font-size: 1.05rem; margin-bottom: 1.2rem; }
      .score-card { background: linear-gradient(135deg, #0f172a 0%, #1e3a5f 100%); color: white; border-radius: 18px; padding: 1.4rem 1.6rem; }
      .score-number { font-size: 3.2rem; font-weight: 800; line-height: 1; }
      .score-label { opacity: 0.8; font-size: 0.9rem; }
      .pill { display: inline-block; background: #e8eef9; color: #1e3a5f; border-radius: 999px; padding: 0.2rem 0.7rem; margin: 0.15rem; font-size: 0.85rem; }
      div[data-testid="stMetric"] { background: #f6f8fc; border: 1px solid #e4eaf3; border-radius: 12px; padding: 0.75rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

if "review" not in st.session_state:
    st.session_state.review = None
    st.session_state.review_role = ""
    st.session_state.review_filename = ""


def render_results() -> None:
    review = st.session_state.review
    if review is None:
        return

    score = max(0, min(10, int(review.overall_score)))
    left, right = st.columns([1, 2], gap="large")
    with left:
        st.markdown(
            f"""
            <div class="score-card">
              <div class="score-label">Overall score vs {st.session_state.review_role}</div>
              <div class="score-number">{score}<span style="font-size:1.3rem;opacity:.75">/10</span></div>
              <div class="score-label" style="margin-top:0.6rem">{st.session_state.review_filename}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        st.subheader("Role fit")
        st.write(review.role_fit_summary)

    st.markdown("### Category scores")
    cats = review.category_scores.model_dump()
    cols = st.columns(len(cats))
    for col, (category, value) in zip(cols, cats.items()):
        with col:
            st.metric(category.replace("_", " ").title(), f"{value}/10")
            st.progress(max(0, min(value, 10)) / 10)

    strengths, issues = st.columns(2)
    with strengths:
        st.markdown("### Strengths")
        for item in review.top_strengths:
            st.success(item)
    with issues:
        st.markdown("### Critical issues")
        for item in review.critical_issues:
            st.warning(item)

    if review.bullet_rewrites:
        st.markdown("### Bullet rewrites")
        st.caption("Truthful rewrites only — no invented metrics or new accomplishments.")
        for bullet in review.bullet_rewrites:
            with st.expander(bullet.original[:90] + ("…" if len(bullet.original) > 90 else "")):
                st.markdown("**Original**")
                st.write(bullet.original)
                st.markdown("**Issue**")
                st.write(bullet.issue)
                st.markdown("**Suggested rewrite**")
                st.info(bullet.suggested_rewrite)

    st.markdown("### Missing keywords")
    if review.missing_keywords:
        pills = " ".join(f'<span class="pill">{kw}</span>' for kw in review.missing_keywords)
        st.markdown(pills, unsafe_allow_html=True)
    else:
        st.write("No major keyword gaps flagged.")

    st.markdown("### Recommended next steps")
    for i, step in enumerate(review.recommended_next_steps, 1):
        st.markdown(f"**{i}.** {step}")

    payload = review.model_dump()
    st.download_button(
        "Download analysis as JSON",
        data=json.dumps(payload, indent=2),
        file_name="resume-review.json",
        mime="application/json",
    )


st.markdown('<div class="hero-kicker">AI resume coach</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-title">Upload a resume. Get an honest scorecard.</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="hero-sub">Structured review for a target role: scores, keyword gaps, and recruiter-style bullet rewrites.</div>',
    unsafe_allow_html=True,
)

if not resolve_api_key():
    st.error(
        "This app needs a Gemini API key. Locally, put `GEMINI_API_KEY` in a `.env` file. "
        "On Streamlit Community Cloud, add it under App settings → Secrets."
    )
    st.stop()

with st.sidebar:
    st.header("Review setup")
    uploaded_file = st.file_uploader("Resume PDF", type=["pdf"])
    target_role = st.text_input(
        "Target role",
        placeholder="e.g. AI/ML Engineer Intern",
    )
    job_description = st.text_area(
        "Job description (optional)",
        placeholder="Paste a posting to ground keywords and role fit.",
        height=180,
    )
    run = st.button("Analyze resume", type="primary", use_container_width=True)
    st.caption("PDFs must contain real text, not a scanned image.")

if run:
    if not uploaded_file:
        st.error("Upload a PDF resume first.")
    elif not target_role.strip():
        st.error("Enter the role you are targeting.")
    else:
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(uploaded_file.getvalue())
                tmp_path = tmp.name
            with st.spinner("Extracting resume text…"):
                resume_text = extract_resume_text(tmp_path)
            with st.spinner(f"Reviewing against {target_role.strip()}…"):
                st.session_state.review = review_resume(
                    resume_text,
                    target_role.strip(),
                    job_description,
                )
                st.session_state.review_role = target_role.strip()
                st.session_state.review_filename = uploaded_file.name
        except Exception as exc:
            st.session_state.review = None
            st.error(str(exc))
        finally:
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

if st.session_state.review:
    render_results()
else:
    empty_1, empty_2, empty_3 = st.columns(3)
    empty_1.info("1. Upload your PDF")
    empty_2.info("2. Name the target role")
    empty_3.info("3. Get scores, rewrites, and next steps")
