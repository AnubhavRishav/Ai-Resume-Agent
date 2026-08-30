# 📄 Resume Review Agent

An AI-powered resume reviewer that scores your resume against a specific job role (and optionally a real job description), then returns structured, honest feedback — category scores, bullet-level rewrites, missing keywords, and prioritized next steps.

Built with **Google's Gemini API** using native structured output, so the model's response is always a validated, typed object — not free-form text you have to parse yourself.

**Live demo:** [https://codectro.streamlit.app/](https://codectro.streamlit.app/)
---

## ✨ Features

- **Role-specific scoring** — not a generic resume grade, evaluated against the exact role you're targeting
- **Optional job description matching** — paste a real posting to ground the review in actual requirements instead of a generic guess
- **Five weighted categories** — role relevance, impact & metrics, ATS keyword coverage, technical depth, and clarity/formatting, each scored 1–10
- **Honest bullet rewrites** — the model is explicitly instructed never to invent achievements or metrics that aren't in the original resume
- **Missing keyword detection** — surfaces the specific skills/tools a recruiter or ATS would search for that your resume doesn't mention
- **Two ways to use it** — a polished Streamlit web app, or a lightweight CLI for quick checks
- **Downloadable results** — export the full analysis as JSON from the web app

---

## 🧠 How it works

```
Resume PDF ──► extract text ──► Gemini (structured output) ──► ResumeReview object
                                        │
                     target role + optional job description
                              provide the grounding context
```

The core of the project is a single Pydantic schema (`ResumeReview`) passed to Gemini as a `response_schema`. Gemini guarantees its output matches that exact shape — no regex parsing, no "hope it's valid JSON" moments. See [`agent.py`](./agent.py) for the full schema and prompt.

---

## 📁 Project structure

```
.
├── agent.py          # Core logic: Gemini client, schema, prompt, review_resume()
├── app.py            # Streamlit web UI
├── cli.py             # Command-line interface
├── pdf_reader.py      # PDF → plain text extraction
├── requirements.txt   # Python dependencies
├── .env               # Your local API key (never commit this — see .gitignore)
└── README.md
```

---

## 🚀 Getting started

### 1. Clone the repo

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get a free Gemini API key

Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey), sign in with a Google account, and create a key. No credit card, no minimum deposit — Gemini has a genuine free tier.

### 5. Add your key

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your-key-here
```

`agent.py` loads this automatically via `python-dotenv`. Never commit this file — it's already listed in `.gitignore`.

---

## 🖥️ Usage

### Option A: Web app (recommended)

```bash
streamlit run app.py
```

Opens a browser window where you can upload a resume, enter the target role, optionally paste a job description, and get a full visual scorecard with expandable bullet rewrites.

### Option B: Command line

```bash
python cli.py your_resume.pdf "AI/ML Engineer Intern"
```

If you omit the role, the CLI will prompt you for it.

---

## ☁️ Deploying the web app for free

This project deploys cleanly to **Streamlit Community Cloud** at no cost:

1. Push this repo to GitHub (`app.py` should be at the repo root)
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub
3. Click **New app**, select this repo and branch, and set the main file to `app.py`
4. Under **Advanced settings → Secrets**, add:
   ```toml
   GEMINI_API_KEY = "your-key-here"
   ```
5. Deploy — you'll get a public URL like `https://<app-name>.streamlit.app`

---

## 🛠️ Tech stack

| Layer | Choice |
|---|---|
| LLM | Google Gemini (`gemini-3.6-flash`) |
| Structured output | Pydantic schemas via `response_schema` |
| PDF parsing | `pypdf` |
| Web UI | Streamlit |
| Config | `python-dotenv` |

---

## 📌 What the model returns

Every review is a `ResumeReview` object:

```python
class ResumeReview(BaseModel):
    overall_score: int
    role_fit_summary: str
    category_scores: CategoryScores       # 5 sub-scores, 1-10 each
    top_strengths: list[str]
    critical_issues: list[str]
    bullet_rewrites: list[BulletRewrite]  # original / issue / suggested_rewrite
    missing_keywords: list[str]
    recommended_next_steps: list[str]
```

---

## ⚠️ Known issue & fix (google-genai client caching)

Earlier versions of this project created a fresh `genai.Client()` on every call (`get_client().models.generate_content(...)`). This can trigger [a known bug in the `google-genai` SDK](https://github.com/googleapis/python-genai/issues/1763) where the underlying HTTP client is torn down before the request completes, raising:

```
RuntimeError: Cannot send a request, as the client has been closed.
```

**Fix:** the client is now created once and cached at module level (see `get_client()` in `agent.py`), avoiding the bug entirely. If you fork this project, keep that caching pattern rather than instantiating a new client per call.

---

## 🗺️ Roadmap / ideas for contributions

- [ ] Add an eval harness — run the agent against a small test set of resumes with known issues and measure accuracy
- [ ] Multi-role comparison — score the same resume against several target roles side by side
- [ ] Search-grounded scoring — pull real, current role requirements from the web instead of relying only on the model's training knowledge
- [ ] Self-critique pass — have the model fact-check its own review for fabricated claims before returning it
- [ ] Support scanned/image PDFs via OCR fallback

---

## 📄 License

MIT — feel free to fork, modify, and use this for your own resume or as a portfolio project.

## 🙋 About

Built as a learning project to understand LLM tool use and structured output — and to actually fix my own resume in the process.
