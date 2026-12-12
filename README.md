# AI Kaam Seekho: free ATS resume check (Python)

Upload a resume PDF, paste a job post, and get:

- **A section by section match.** The job post is split into its own sections (Requirements, Responsibilities, Nice to have) and each line is checked against your resume, so you see which parts you answer and which you do not.
- **The three changes that move the number most**, each with the exact words to add.
- **How the resume reads on its own**: contact line, headings, bullets with numbers, length.

**Important:** this is an estimate from the words in your resume and the job post. It is not any company's real ATS, and a good score does not promise an interview. Use it to find fixable gaps, and only add skills you truly have.

Live: https://ai-kaam-seekho-ats-checker.onrender.com (free hosting, so the first load after idle can take about a minute)

## How the score works

```
overall = 0.65 x job post match + 0.35 x resume quality      (quality only, if no job post)
```

**Job post match.** The posting is split into sections and lines. A line in *Requirements* counts 3, a line in *Responsibilities* 2, a line in *Nice to have* 1. Each line is either covered (all its known skills appear in the resume), partly covered (some do), or missing. Lines with no recognisable skill are compared on their content words. The match is the share of that weight you cover.

**Resume quality.** Contact line (email, phone, LinkedIn, GitHub) 20%, headings 25%, bullets 40% (action verb first, a number in the bullet, no "responsible for", under 30 words), length and format 15%.

**The three fixes** are ranked by the points they would actually add: a missing must-have skill is worth the weight it carries in the posting, a missing heading is worth the quality points it costs, and so on. That is why the list changes with every job post.

## Run it

```bash
pip install -r requirements.txt
python app.py            # http://localhost:5000
python ats_checker.py sample_resume_full.pdf sample_jd_backend.txt
python ats_checker.py sample_resume_full.pdf sample_jd_backend.txt --json
```

## What it reads

| Format | How |
|---|---|
| PDF | `pypdf`, text layer only. A scan or a photo has no text and is flagged instead of scored. |
| .docx | Read straight from the zip, no extra dependency. |
| .txt | Plain text. |

Nothing is stored: the file is read in memory and dropped when the response is sent. No account, no signup, no analytics.

## Where to change things

- `lexicon.py`: every skill, tool and soft skill the checker knows, with its aliases. Add your field's terms here; nothing else needs to change.
- `ats_core.py`: document reading, job post parsing, scoring, and the fix generator.
- `app.py`, `index.html`, `_results.html`: the web page. Templates sit at the repo root so the app is a flat set of files.
- `test_core.py`: `python -m pytest -q` (17 tests: reading, parsing, scoring, fixes, the web form).

## Limits

- Keyword and structure heuristics only. It does not know any employer's real rules, and two companies with the same posting can rank you differently.
- The lexicon is small (about 150 terms across tech, data, product and support roles). A posting in a field it does not know scores on content words only.
- A scanned PDF, a two-column layout or text in tables can read out of order.
- The fix suggestions are templates. The bracketed parts, like `[N]` and `[X]`, are facts only you can fill in, and a number you cannot defend is worse than no number.
- `sample_*` files are made up ("Rahul Sharma"), not a real person.

## Deploy your own

`render.yaml` is included: connect the repo on Render, free web service, start command `gunicorn app:app`. `.github/workflows/keepalive.yml` pings the service every ten minutes so the free instance does not sleep.

## Channel

Built on the AI Kaam Seekho YouTube channel, Python for Jobs series. MIT license, use it freely.
