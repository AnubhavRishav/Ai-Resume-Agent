# Resume Review Agent


**Live demo:** [https://codectro.streamlit.app/](https://codectro.streamlit.app/)




Upload a resume PDF, name the role you want, and get a structured review: category scores, keyword gaps, honest bullet rewrites, and next steps.

The live UI is a Streamlit app (`app.py`). Gemini returns JSON that matches a Pydantic schema, so the page can render a real scorecard instead of free-form text.

## Run locally

1. Create a [Gemini API key](https://aistudio.google.com/apikey).
2. Install dependencies (preferably in a virtualenv):

   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and paste your key:

   ```bash
   GEMINI_API_KEY=your-key-here
   ```

4. Start the site:

   ```bash
   streamlit run app.py
   ```

CLI (optional):

```bash
python cli.py your_resume.pdf "AI/ML Engineer Intern"
```

## Deploy the UI on Streamlit Community Cloud (free)

This is the public website for the repo.

1. Push this project to GitHub (already the intended layout: `app.py` at the repo root).
2. Go to [share.streamlit.io](https://share.streamlit.io), sign in with GitHub, and click **New app**.
3. Select this repository, branch `main`, and set the main file to `app.py`.
4. Under **Advanced settings → Secrets**, add:

   ```toml
   GEMINI_API_KEY = "your-key-here"
   ```

5. Deploy. Streamlit will give you a URL like `https://<app-name>.streamlit.app`.

Never commit `.env`, `.env.txt`, or Streamlit secrets. The API key stays in Cloud secrets / your local env file.

## What the model returns

`agent.py` asks Gemini for a `ResumeReview` object:

- overall score and role-fit summary
- five category scores (1–10)
- strengths and critical issues
- bullet rewrites that must stay truthful
- missing keywords and recommended next steps

Paste a job description in the sidebar to ground keyword coverage in a real posting.
