import ats_core as c

RESUME = """Rahul Sharma
rahul@example.com +91 98765 43210 linkedin.com/in/x github.com/x
Summary
Student.
Experience
- Built 6 REST APIs with FastAPI used by 3 teams
- Reduced load time from 40 s to 9 s with SQL indexes
- Responsible for fixing bugs
Education
B.Tech 2027
Skills
Python, SQL, Git
""" + "word " * 160


def test_keyword_full_match():
    k = c.keyword_match("Python and SQL", "We need python and sql")
    assert k["score"] == 100 and k["missing"] == []


def test_keyword_missing_sorted_by_weight():
    k = c.keyword_match("git", "python docker machine learning")
    assert k["missing"][0] in ("python", "machine learning") and "docker" == k["missing"][-1]
    assert k["score"] == 0


def test_keyword_no_skills_in_jd_is_none():
    assert c.keyword_match("python", "we sell shoes")["score"] is None


def test_alias_postgres_counts_as_sql():
    assert c.keyword_match("postgres", "sql required")["score"] == 100


def test_word_boundary_no_false_match():
    assert c.keyword_match("javascripts", "javascript")["score"] == 0
    assert c.keyword_match("ml", "machine learning")["score"] == 100


def test_sample_scores_unchanged():
    resume = "Python developer. Built REST APIs with FastAPI and SQL. Skills: Python, SQL, Pandas, Git. Stock dashboard using Python and Pandas"
    jd = "Python SQL FastAPI Docker AWS REST API Git"
    k = c.keyword_match(resume, jd)
    assert set(k["missing"]) == {"docker", "aws"}


def test_sections_detected():
    s = c.find_sections(RESUME)
    assert {"summary", "experience", "education", "skills"} <= set(s)


def test_missing_section_gives_fix():
    r = c.analyze("Rahul\nrahul@example.com\n" + "word " * 200)
    assert any("Experience" in f for f in r["fixes"])


def test_bullets_action_and_quant():
    b = c.analyze_bullets(["Built an API for 3 teams", "Responsible for bugs", "Reduced time by 40%"])
    assert b["count"] == 3 and b["action_verb"] == 2 and b["quantified"] == 2 and len(b["weak"]) == 1


def test_no_bullets_zero():
    assert c.analyze_bullets([])["score"] == 0


def test_contact_detection():
    r = c.analyze(RESUME)
    assert r["contact"]["email"] and r["contact"]["phone"] and r["contact"]["linkedin"] and r["contact"]["github"]


def test_short_text_flags_scanned_pdf():
    r = c.analyze("Rahul python", "python")
    assert r["format"]["score"] <= 50 and any("extractable" in f or "little text" in f for f in r["fixes"])


def test_overall_blends_keyword_and_quality():
    r = c.analyze(RESUME, "python sql docker")
    assert r["keyword"]["missing"] == ["docker"]
    assert r["overall"] == round(0.6 * r["keyword"]["score"] + 0.4 * r["quality"])


def test_no_jd_uses_quality_only():
    r = c.analyze(RESUME)
    assert r["keyword"] is None and r["overall"] == r["quality"]


def test_disclaimer_always_present():
    assert "not any employer" in c.analyze(RESUME)["disclaimer"].lower()


def test_web_app_post(tmp_path):
    import app
    cl = app.app.test_client()
    r = cl.post("/", data={"resume_text": RESUME, "jd": "python sql docker"})
    assert r.status_code == 200 and b"docker" in r.data and b"not any company" in r.data.lower()
    assert b"Add your resume" in cl.post("/", data={"resume_text": "hi"}).data
    assert cl.get("/").status_code == 200


def test_bullets_fallback_when_glyph_lost():
    txt = "Experience\nBuilt 6 REST APIs with FastAPI used by 3 teams\nReduced load time from 40 s to 9 s\nEducation\nB.Tech"
    assert len(c.bullets(txt)) == 2
