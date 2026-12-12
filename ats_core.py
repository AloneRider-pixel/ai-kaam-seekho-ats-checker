"""ats_core.py - resume analysis used by the CLI and the web app.

HONEST FRAMING: everything here is a keyword and structure ESTIMATE. It is not any employer's
real ATS, and a high score does not guarantee an interview. Use it to find fixable gaps.
Pure standard library plus pypdf (only for reading PDFs).
"""
import re
from io import BytesIO

# skill -> (weight, aliases). Weight 2 = core, 1 = nice to have. Edit to fit your field.
SKILLS = {
    "python": (2, ["python"]),
    "sql": (2, ["sql", "mysql", "postgresql", "postgres"]),
    "machine learning": (2, ["machine learning", "ml"]),
    "pandas": (1, ["pandas"]), "numpy": (1, ["numpy"]),
    "fastapi": (1, ["fastapi"]), "flask": (1, ["flask"]), "django": (1, ["django"]),
    "rest api": (1, ["rest api", "rest apis", "restful"]),
    "docker": (1, ["docker"]), "kubernetes": (1, ["kubernetes", "k8s"]),
    "aws": (1, ["aws", "amazon web services"]), "git": (1, ["git", "github"]),
    "pytest": (1, ["pytest"]), "javascript": (1, ["javascript"]),
    "react": (1, ["react", "reactjs"]), "tensorflow": (1, ["tensorflow"]), "pytorch": (1, ["pytorch"]),
}

SECTIONS = {
    "summary": r"^(professional\s+)?(summary|objective|profile|about me)\b",
    "experience": r"^(work\s+|professional\s+)?(experience|internships?|employment)\b",
    "education": r"^(education|academics?|qualifications?)\b",
    "skills": r"^(technical\s+)?skills\b",
    "projects": r"^(personal\s+|academic\s+)?projects?\b",
}
ACTION_VERBS = set("""built build developed develop designed design implemented implement created create
led lead managed manage automated automate analyzed analyse analysed analyze optimized optimise optimised optimize
reduced reduce increased increase improved improve deployed deploy launched launch wrote write delivered deliver
migrated migrate integrated integrate tested test trained train shipped ship maintained maintain architected architect
scaled scale debugged debug refactored refactor collaborated collaborate mentored mentor engineered engineer
configured configure monitored monitor processed process visualized visualise visualised visualize cleaned clean
evaluated evaluate researched research fixed fix documented document used use supported support handled handle
ran run reviewed review coordinated coordinate drafted draft prepared prepare owned own drove drive presented present
planned plan audited audit validated validate verified verify troubleshot troubleshoot resolved resolve""".split())
WEAK = ["responsible for", "worked on", "helped with", "helped in", "involved in", "assisted in", "duties included"]
BULLET = re.compile(r"^\s*([\u2022\u25cf\u25aa\-\*\u2013>]|\d+[.)])\s+")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(\+?\d[\d\s\-()]{8,}\d)")


def read_pdf(data):
    """Return (text, pages) from PDF bytes."""
    from pypdf import PdfReader
    r = PdfReader(BytesIO(data))
    return "\n".join((p.extract_text() or "") for p in r.pages), len(r.pages)


def present(text, aliases):
    return any(re.search(rf"(?<![\w+#]){re.escape(a)}(?![\w+#])", text) for a in aliases)


def keyword_match(resume, jd):
    resume, jd = resume.lower(), jd.lower()
    need = {s: w for s, (w, al) in SKILLS.items() if present(jd, al)}
    have = {s for s, (w, al) in SKILLS.items() if present(resume, al)}
    total = sum(need.values())
    got = sum(w for s, w in need.items() if s in have)
    missing = sorted((s for s in need if s not in have), key=lambda s: -need[s])
    return {"score": round(100 * got / total) if total else None,
            "missing": missing, "matched": sorted(s for s in need if s in have), "needed": sorted(need)}


def find_sections(text):
    found = {}
    for line in text.splitlines():
        t = line.strip().rstrip(":").strip()
        if 0 < len(t) <= 40:
            for name, pat in SECTIONS.items():
                if name not in found and re.search(pat, t, re.I):
                    found[name] = t
    return found


def bullets(text):
    """Explicit bullet lines. Many PDFs lose the bullet glyph on extraction, so if none are found
    fall back to sentence-like lines (6+ words) inside the Experience/Projects sections."""
    out = [BULLET.sub("", l).strip() for l in text.splitlines() if BULLET.match(l)]
    if out:
        return out
    cur = None
    for line in text.splitlines():
        t = line.strip().rstrip(":").strip()
        if not t:
            continue
        hit = next((n for n, p in SECTIONS.items() if len(t) <= 40 and re.search(p, t, re.I)), None)
        if hit:
            cur = hit
        elif cur in ("experience", "projects") and len(t.split()) >= 6 and not EMAIL.search(t):
            out.append(t)
    return out


def analyze_bullets(bl):
    if not bl:
        return {"count": 0, "score": 0, "action_verb": 0, "quantified": 0, "weak": [], "long": 0}
    act = sum(1 for b in bl if b.split()[0].lower().strip(",.:") in ACTION_VERBS)
    quant = sum(1 for b in bl if re.search(r"\d", b))
    weak = [b for b in bl if any(w in b.lower() for w in WEAK)]
    long_ = sum(1 for b in bl if len(b.split()) > 30)
    score = round(100 * (0.45 * act / len(bl) + 0.4 * min(1, quant / max(1, len(bl)) / 0.5) + 0.15 * (1 - len(weak) / len(bl))))
    score -= 5 * long_
    return {"count": len(bl), "score": max(0, min(100, score)), "action_verb": act, "quantified": quant,
            "weak": weak[:5], "long": long_}


def analyze(resume_text, jd_text="", pages=None):
    text = resume_text or ""
    words = len(text.split())
    fixes = []
    # --- contact
    contact = {"email": bool(EMAIL.search(text)), "phone": bool(PHONE.search(text)),
               "linkedin": "linkedin.com" in text.lower(), "github": "github.com" in text.lower()}
    c_score = 50 * contact["email"] + 30 * contact["phone"] + 10 * contact["linkedin"] + 10 * contact["github"]
    if not contact["email"]: fixes.append("Add an email address near the top.")
    if not contact["phone"]: fixes.append("Add a phone number near the top.")
    if not contact["linkedin"]: fixes.append("Add your LinkedIn URL (optional but expected).")
    # --- sections
    sec = find_sections(text)
    must = ["experience", "education", "skills"]
    s_score = round(100 * (sum(k in sec for k in must) / 3 * 0.8 + (("summary" in sec) or ("projects" in sec)) * 0.2))
    for k in must:
        if k not in sec:
            fixes.append(f"No clear '{k.capitalize()}' heading found. Use a plain heading so parsers can find it.")
    if "projects" not in sec and "experience" not in sec:
        fixes.append("Add Projects or Experience so there is evidence for your skills.")
    # --- bullets
    b = analyze_bullets(bullets(text))
    if b["count"] == 0:
        fixes.append("No bullet points detected. Describe work as short bullets, one result per bullet.")
    else:
        if b["action_verb"] < b["count"] * 0.6:
            fixes.append("Start more bullets with an action verb (Built, Reduced, Automated).")
        if b["quantified"] < b["count"] * 0.4:
            fixes.append("Add numbers to more bullets (users, %, time saved, rows processed). Only numbers that are true.")
        for w in b["weak"][:2]:
            fixes.append(f"Weak phrasing: '{w[:60]}'. Say what you did and the result.")
    # --- format
    f_score = 100
    f_notes = []
    if words < 100:
        f_score -= 50; f_notes.append(f"Only {words} words: too short, or the PDF has no extractable text (scanned image?).")
        fixes.insert(0, "Very little text was read. If your PDF is a scan or image, export a text PDF.")
    elif words > 900:
        f_score -= 25; f_notes.append(f"{words} words is long for a fresher resume.")
        fixes.append("Trim to 1 page (about 350-700 words) for early-career roles.")
    if pages and pages > 2:
        f_score -= 25; f_notes.append(f"{pages} pages.")
        fixes.append("Keep it to 1 page, 2 at most.")
    if re.search(r"[\u2610\u25a1\ufffd]", text): f_score -= 15; f_notes.append("Odd symbols found (fonts or icons that parsers may not read).")
    f_score = max(0, f_score)
    # --- keyword
    km = keyword_match(text, jd_text) if jd_text.strip() else None
    if km and km["missing"]:
        fixes.insert(0, "Skills the job asks for that your resume does not mention: " + ", ".join(km["missing"]) + ". Add only the ones you truly have.")
    quality = round(0.2 * c_score + 0.3 * s_score + 0.35 * b["score"] + 0.15 * f_score)
    overall = round(0.6 * km["score"] + 0.4 * quality) if km and km["score"] is not None else quality
    return {"overall": overall, "keyword": km, "quality": quality,
            "contact": {**contact, "score": c_score}, "sections": {"found": sec, "score": s_score},
            "bullets": b, "format": {"words": words, "pages": pages, "score": f_score, "notes": f_notes},
            "fixes": fixes[:8],
            "disclaimer": "Keyword and structure estimate. Not any employer's real ATS."}
