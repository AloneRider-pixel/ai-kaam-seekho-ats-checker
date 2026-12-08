# AI Kaam Seekho: Free ATS Resume Checker (Python)

Checks your resume against a job description and tells you what to fix: missing keywords, missing sections, weak bullets, format problems.

**Important:** this is a keyword and structure estimate. It is not the real ATS of any company, and a high score does not guarantee an interview. Real hiring systems differ. Use it to spot fixable gaps, and only add skills you truly have.

![Web version](screenshot-web.png)

## Two ways to use it

**1. Web version** (no install): upload a PDF or paste text, paste the job post, see the score, missing keywords and fixes. Nothing is stored; the file is read in memory. Live: https://ai-kaam-seekho-ats-checker.onrender.com (free hosting, so the first load after idle can take about a minute).

Run it yourself:

```bash
pip install -r requirements.txt
python app.py        # http://localhost:5000
```

**2. Command line**

```bash
python ats_checker.py sample_resume.pdf sample_jd_backend.txt sample_jd_data.txt sample_jd_ml.txt
```

```
 78/100  sample_jd_backend.txt  missing: docker, aws
 71/100  sample_jd_data.txt     missing: machine learning
 50/100  sample_jd_ml.txt       missing: machine learning, docker, aws
```

Full report (sections, bullets, format, ordered fixes):

```bash
python ats_checker.py sample_resume_full.pdf sample_jd_backend.txt --report
```

![CLI report](screenshot-cli.png)

Add `--json` for machine-readable output. Resume can be `.pdf` or `.txt`.

## What it checks

| Check | How it is scored |
|---|---|
| Keyword match | Weighted skills from the job post (core = 2, nice to have = 1, aliases like postgres = sql) found in your resume. Skills outside the table in `ats_core.py` are ignored; edit it for your field. |
| Contact | Email, phone, LinkedIn, GitHub present. |
| Sections | Experience, Education, Skills headings found (plus Summary or Projects). |
| Bullets | Share starting with an action verb, share with a number, weak phrases ("responsible for", "worked on"), very long bullets. If your PDF drops bullet symbols, sentence-like lines inside Experience/Projects are used instead. |
| Format | Word count (too short can mean a scanned PDF), too long, page count, odd symbols. |

Overall estimate = 60% keyword match + 40% resume quality when a job description is given; quality only otherwise.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q      # 17 tests covering scoring, sections, bullets, and the web form
```

## Deploy your own (free)

`render.yaml` is included: connect the repo on Render, free web service, start command `gunicorn app:app`.

## Limits

- Keyword and structure heuristics only. It does not know any employer's real rules.
- Scanned PDFs (images) have no text and will be flagged.
- Skill list is small (Python and data/backend roles). Add yours in `ats_core.py`.
- Section and bullet detection is rule-based and can miss unusual layouts.
- The `sample_*` files are made up ("Rahul Sharma"), not a real person.

## Channel

Built on the AI Kaam Seekho YouTube channel, Python for Jobs series. MIT license, use it freely.
