import io
import re

import pytest

import ats_core as c
from samples import SAMPLE_JD

RESUME = """Rahul Sharma
rahul.sharma@example.com | +91 98765 43210 | linkedin.com/in/rahul-sharma | github.com/rahul

Summary
Final-year CS student building Python backends.

Experience
Backend Intern, Demo Tech (Jun 2026 - Aug 2026)
- Built 6 REST APIs with FastAPI and PostgreSQL used by 3 internal teams
- Reduced report generation time from 40 s to 9 s by adding SQL indexes
- Responsible for fixing bugs in the admin dashboard

Projects
Stock dashboard
- Developed a Pandas pipeline processing 120,000 rows of price data daily

Education
B.Tech Computer Science, Demo Institute, 2027, CGPA 8.1

Skills
Python, SQL, Pandas, FastAPI, Git, Pytest
"""

JD = """Backend Developer

Responsibilities
- Build REST APIs with Python and FastAPI
- Deploy services on AWS using Docker

Requirements
- 2+ years of Python experience
- Strong SQL
- Hands-on Docker and AWS

Nice to have
- Kubernetes

Benefits
- Health insurance
"""


def test_reads_sample_pdf():
    text, pages, err = c.read_document(open("sample_resume_full.pdf", "rb").read(), "r.pdf")
    assert err is None and pages == 1 and len(text.split()) > 50


def test_scanned_pdf_is_flagged():
    from pypdf import PdfWriter
    buf = io.BytesIO()
    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    w.write(buf)
    _text, _pages, err = c.read_document(buf.getvalue(), "blank.pdf")
    assert err and "scan" in err


def test_reads_docx():
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml",
                   "<w:document><w:body><w:p><w:r><w:t>Python developer</w:t></w:r></w:p>"
                   "<w:p><w:r><w:t>Skills: Python, SQL</w:t></w:r></w:p></w:body></w:document>")
    text, _pages, err = c.read_document(buf.getvalue(), "cv.docx")
    assert err is None and "Python developer" in text and "Skills" in text


def test_job_post_is_split_into_sections():
    job = c.parse_job(JD)
    kinds = {s["name"]: s["kind"] for s in job["sections"]}
    assert kinds["Requirements"] == "must" and kinds["Responsibilities"] == "resp"
    assert kinds["Nice to have"] == "nice"
    assert "Benefits" not in kinds
    assert job["role"] == "Backend Developer"


def test_requirement_status():
    job = c.parse_job(JD)
    r = c.parse_resume(RESUME)
    m = c.score_match(r, job["sections"])
    items = {i["text"]: i["status"] for s in m["sections"] for i in s["items"]}
    assert items["Build REST APIs with Python and FastAPI"] == "covered"
    assert items["Hands-on Docker and AWS"] == "missing"
    assert 0 < m["score"] < 100


def test_terms_are_whole_words():
    assert c.terms_in("javascript") == {"javascript"}
    assert "java" not in c.terms_in("javascript only")
    assert c.terms_in("c++ and c#") == {"c++", "c#"}


def test_fixes_are_three_and_sorted():
    r = c.analyze(RESUME, JD, 1)
    assert len(r["fixes"]) == 3
    impacts = [f["impact"] for f in r["all_fixes"]]
    assert impacts == sorted(impacts, reverse=True)
    assert all(f["add"] for f in r["fixes"])


def test_missing_skill_fix_names_the_skill():
    r = c.analyze(RESUME, JD, 1)
    skill_fix = next(f for f in r["all_fixes"] if f["kind"] == "skill")
    assert "Docker" in skill_fix["add"] and "AWS" in skill_fix["add"]


def test_no_job_post_scores_quality_only():
    r = c.analyze(RESUME, "", 1)
    assert r["match"] is None and r["overall"] == r["quality"]


def test_vague_job_post_is_explained():
    r = c.analyze(RESUME, "we sell shoes", 1)
    assert r["match"] is None and r["jd_note"]


def test_overall_blends_match_and_quality():
    r = c.analyze(RESUME, JD, 1)
    assert r["overall"] == round(0.65 * r["match"]["score"] + 0.35 * r["quality"])


def test_disclaimer_present():
    assert "not any company" in c.analyze(RESUME)["disclaimer"]


def test_weak_bullet_gets_rewritten():
    r = c.analyze(RESUME.replace("- Responsible for fixing bugs in the admin dashboard",
                                 "- Responsible for fixing bugs in the admin dashboard"), JD, 1)
    weak = [f for f in r["all_fixes"] if f["kind"] == "weak"]
    assert weak and weak[0]["add"].startswith("Owned")


def test_web_form_with_upload():
    import app as web
    client = web.app.test_client()
    r = client.post("/", data={
        "jd": JD,
        "resume": (io.BytesIO(open("sample_resume_full.pdf", "rb").read()), "cv.pdf"),
    }, content_type="multipart/form-data")
    body = r.data.decode()
    assert r.status_code == 200 and "match with this job post" in body and "not any company" in body


def test_web_form_needs_job_post():
    import app as web
    client = web.app.test_client()
    r = client.post("/", data={"resume_text": RESUME, "jd": "too short"})
    assert "Paste the job post" in r.data.decode()


def test_web_sample_route():
    import app as web
    client = web.app.test_client()
    r = client.get("/?sample=1")
    assert r.status_code == 200 and "sample result" in r.data.decode().lower()


def test_web_health():
    import app as web
    assert web.app.test_client().get("/health").json["ok"] is True
