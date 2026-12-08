# AI Kaam Seekho: Free ATS Resume Checker (Python)

A small Python script that compares your resume with a job description and tells you which skills the job asks for that your resume does not mention.

**Important:** this is a keyword-match estimate. It is not the real ATS of any company, and a high score does not guarantee an interview. Real hiring systems differ. Use it to spot missing keywords, then only add skills you truly have.

## Use it

```bash
pip install -r requirements.txt
python ats_checker.py sample_resume.pdf sample_jd_backend.txt
```

Output on the included sample files:

```
 78/100  sample_jd_backend.txt  missing: docker, aws
```

Check one resume against several jobs at once:

```bash
python ats_checker.py sample_resume.pdf sample_jd_backend.txt sample_jd_data.txt sample_jd_ml.txt
```

```
 78/100  sample_jd_backend.txt  missing: docker, aws
 71/100  sample_jd_data.txt     missing: machine learning
 50/100  sample_jd_ml.txt       missing: machine learning, docker, aws
```

Add `--json` for machine-readable output. Resume can be `.pdf` or `.txt`.

The `sample_*` files are made up for the demo.

## How the score works

- The script has a skills table (`SKILLS` in `ats_checker.py`). Each skill has a weight: 2 for a core skill, 1 for nice to have, plus aliases (for example `postgres` counts as `sql`).
- It finds which skills appear in the job description. Those are the "needed" skills.
- Score = weight of needed skills found in your resume / total weight of needed skills, times 100.
- Skills not in the table are ignored. Edit the table to fit your field.

## Limits

- Keyword match only. No layout, formatting or experience-level checks.
- Scanned PDFs (images) have no text, so they score 0.
- The sample resume is made up ("Rahul Sharma"), not a real person.

## Channel

Built on the AI Kaam Seekho YouTube channel, Python for Jobs series, Part 1. MIT license, use it freely.
