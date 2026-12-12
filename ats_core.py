"""ats_core.py - resume vs job post analysis for the AI Kaam Seekho ATS checker.

HONEST FRAMING: everything here is an estimate built from the words in a resume and the
words in a job post. It is not any company's real applicant tracking system, and a good
score does not promise an interview. It is useful for one thing: finding the gaps a
recruiter would notice, and the exact words that close them.

Pure standard library, plus pypdf for PDFs.
"""
import re
import zipfile
from io import BytesIO

from lexicon import TERMS, BULLET_TEMPLATE, CATEGORY_LABEL

DISCLAIMER = ("An estimate from the words in your resume and the job post, not any company's "
              "real ATS. A good score does not promise an interview.")


# --------------------------------------------------------------------------- matching
def _rx(alias):
    """Whole-word regex for an alias. +, #, . and / are treated as part of the word."""
    return re.compile(r"(?<![A-Za-z0-9+#])" + re.escape(alias) + r"(?![A-Za-z0-9+#])", re.I)


ALIASES = [(term, cat, _rx(a)) for term, (cat, al) in TERMS.items() for a in al]


def terms_in(text):
    """Canonical terms present in a piece of text."""
    return {term for term, _cat, rx in ALIASES if rx.search(text)}


def has_term(text, term):
    return any(rx.search(text) for t, _c, rx in ALIASES if t == term)


EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?:\+?\d[\d\s\-().]{8,}\d)")
LINKEDIN = re.compile(r"linkedin\.com/[\w\-/]+", re.I)
GITHUB = re.compile(r"github\.com/[\w\-/]+", re.I)
URL = re.compile(r"(?<![\w@])((?:https?://)?(?:www\.)?[a-z0-9-]+\.(?:com|in|io|dev|me|org|net|app|ai)(?:/[\w\-./?=#]*)?)", re.I)


# --------------------------------------------------------------------------- documents
def read_pdf(data):
    """(text, page_count) from PDF bytes. Text is page by page, in reading order."""
    from pypdf import PdfReader
    reader = PdfReader(BytesIO(data))
    pages = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pages.append("")
    return "\n".join(pages), len(reader.pages)


def read_docx(data):
    """(text, None) from a .docx, using only the zip and the XML inside it."""
    with zipfile.ZipFile(BytesIO(data)) as z:
        xml = z.read("word/document.xml").decode("utf-8", "ignore")
    xml = re.sub(r"</w:p>", "\n", xml)
    xml = re.sub(r"<w:tab[^>]*/>", "\t", xml)
    xml = re.sub(r"<[^>]+>", "", xml)
    text = (xml.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
               .replace("&quot;", '"').replace("&apos;", "'"))
    return text, None


def read_document(data, filename=""):
    """(text, page_count, error). error is a sentence for the reader, or None."""
    name = (filename or "").lower()
    if name.endswith(".pdf") or data[:4] == b"%PDF":
        try:
            text, pages = read_pdf(data)
        except Exception:
            return "", None, "That PDF could not be opened. It may be password protected or damaged. Try exporting it again, or paste the text instead."
        if len(text.split()) < 30:
            return "", pages, ("That PDF has almost no text in it, so it is probably a scan or a photo. "
                               "Export a text PDF from Word or Google Docs, or paste the text.")
        return text, pages, None
    if name.endswith(".docx") or data[:2] == b"PK":
        try:
            return read_docx(data)[0], None, None
        except Exception:
            return "", None, "That .docx could not be read. Save it as a PDF and try again."
    try:
        return data.decode("utf-8", "ignore"), None, None
    except Exception:
        return "", None, "That file type is not supported. Upload a PDF or a .docx."


# --------------------------------------------------------------------------- resume
SECTION_PATTERNS = [
    ("summary", r"^(professional\s+|career\s+)?(summary|objective|profile|about\s*me|about)\b"),
    ("experience", r"^((work|professional|employment|industry)\s+)?(experience|internships?|employment|work\s+history)\b"),
    ("education", r"^(education|academics?|academic\s+background|qualifications?)\b"),
    ("skills", r"^(technical\s+|core\s+|key\s+)?(skills|skill\s+set|technologies|tech\s+stack)\b"),
    ("projects", r"^((personal|academic|key|major|mini)\s+)?projects?\b"),
    ("certifications", r"^(certifications?|licenses?|courses?|training)\b"),
    ("achievements", r"^(achievements?|awards?|honors?|honours?|accomplishments?|activities|positions?\s+of\s+responsibility|extra[- ]?curricular)\b"),
    ("languages", r"^(languages?\s+known|languages)\b"),
]

BULLET = re.compile(r"^\s*(?:[-\u2022\u25cf\u25aa\u2023\u2043\u00b7\u27a2\u2713\u2714\u25ba\u25b8\u25c6\u25c7\u2605\u2606\ue000-\uf8ff]|\d{1,2}[.)])\s+")


def section_of(line):
    t = line.strip().rstrip(":").strip()
    if not t or len(t) > 45 or t.endswith("."):
        return None
    low = t.lower()
    for name, pat in SECTION_PATTERNS:
        if re.match(pat, low):
            return name
    return None


def split_sections(text):
    """{section: [lines]} plus an 'other' bucket for everything before the first heading."""
    out, current = {}, "other"
    for line in text.splitlines():
        hit = section_of(line)
        if hit:
            current = hit
            out.setdefault(current, [])
            continue
        if line.strip():
            out.setdefault(current, []).append(line.rstrip())
    return out


def bullets(text, sections=None):
    """Bullet lines, cleaned. If a PDF dropped the glyph, fall back to sentence-like lines
    inside Experience and Projects."""
    lines = [BULLET.sub("", l).strip() for l in text.splitlines() if BULLET.match(l)]
    lines = [l for l in lines if len(l.split()) >= 3]
    if lines:
        return lines
    sections = sections or split_sections(text)
    for name in ("experience", "projects"):
        for line in sections.get(name, []):
            t = line.strip()
            if len(t.split()) >= 6 and not EMAIL.search(t) and not t.endswith(":"):
                lines.append(t)
    return lines


def parse_resume(text):
    text = text or ""
    sections = split_sections(text)
    return {
        "text": text,
        "words": len(text.split()),
        "sections": sections,
        "terms": terms_in(text),
        "email": bool(EMAIL.search(text)),
        "phone": bool(PHONE.search(text)),
        "linkedin": bool(LINKEDIN.search(text)),
        "github": bool(GITHUB.search(text)),
        "bullets": bullets(text, sections),
        "lines": [l.strip() for l in text.splitlines() if l.strip()],
    }
# --------------------------------------------------------------------------- job post
JD_SECTIONS = [
    ("ignore", r"about (us|the company|the team)|benefits?|perks?|why (join|work)|compensation|salary|equal opportunit|how to apply|apply (now|here|at)|our (company|culture|values)|work (from|location)|job type|industry|department|role type|employment type|openings?|stipend|ctc|shift|deadline|website|contact"),
    ("nice", r"nice to have|good to have|preferred|preferable|bonus|added advantage|advantage|desirable|optional|plus point"),
    ("resp", r"responsibilit|what you.?ll do|what you will do|the role|day[- ]to[- ]day|your (job|role)|duties|about the role|what we expect|you will be|key tasks"),
    ("must", r"requirement|qualification|must[- ]have|what (you|we).{0,25}(need|looking for)|skills|who you are|we are looking for|essential|eligibility|experience needed|you have|you bring"),
]

STOP = set("""a an the and or of to in for with on at by from as is are be been being will would should
can could may might must have has had do does did not no your you we our their they it its this that
these those who whom which what when where how all any both each few more most other some such than
then there about into over under again further once here why while very just also able ability strong
good excellent knowledge understanding experience work working team teams role job candidate candidates
company please apply looking join us etc plus years year month months day days""".split())

BULLET_ANY = re.compile(r"^\s*(?:[-\u2022\u25cf\u25aa\u2023\u2043\u00b7\u2713\u25ba\u25b8\u25c6]|\d{1,2}[.)])\s+")
YEARS = re.compile(r"(\d{1,2})\s*(?:\+|plus)?\s*(?:-|to)?\s*(\d{1,2})?\s*\+?\s*year", re.I)
DEGREE = re.compile(r"\b(b\.?tech|b\.?e\b|bachelor|b\.?sc|bca|mca|m\.?tech|master|mba|any graduate|graduation|degree)\b", re.I)


def _words(text):
    out = set()
    for w in re.findall(r"[a-z][a-z+#.]{2,}", text.lower()):
        w = w.strip(".")
        if w in STOP or len(w) < 4:
            continue
        out.add(w[:-1] if w.endswith("s") and len(w) > 5 else w)
    return out


def _clean_item(line):
    t = BULLET_ANY.sub("", line).strip()
    t = re.sub(r"\s+", " ", t).strip(" -;:|")
    return t


ROLE_RX = re.compile(r"\b(developer|engineer|analyst|intern|internship|manager|designer|scientist|consultant|associate|executive|specialist|architect|tester|administrator|recruiter|accountant)\b", re.I)


def parse_job(jd_text):
    """Split a job post into requirement lines tagged must / resp / nice, plus the role title."""
    sections, current = [], {"name": "The job post", "kind": "must", "items": []}
    sections.append(current)
    lines = [l for l in (jd_text or "").splitlines()]
    role = None
    for raw in lines[:6]:
        t = raw.strip()
        if not t or BULLET_ANY.match(raw):
            continue
        if len(t.split()) <= 12 and ROLE_RX.search(t) and not t.endswith("."):
            role = re.split(r"\s+[-|\u2013]\s+|\s*\(", t)[0].strip()[:70]
            break
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        is_heading = len(line) <= 70 and not line.endswith(".") and not BULLET_ANY.match(line)
        if is_heading:
            low = line.lower()
            kind = next((k for k, pat in JD_SECTIONS if re.search(pat, low)), None)
            if kind:
                current = {"name": line.rstrip(":").strip()[:60], "kind": kind, "items": []}
                sections.append(current)
                continue
        pieces = [line] if BULLET_ANY.match(raw) or len(line.split()) <= 30 else re.split(r"(?<=[.;])\s+", line)
        for piece in pieces:
            item = _clean_item(piece)
            terms = sorted(terms_in(item))
            if (len(item.split()) < 3 and not terms) or len(item) > 260:
                continue
            if re.search(r"(equal opportunity|apply|resume to|@|http|www\.)", item, re.I):
                continue
            years = YEARS.search(item)
            if role and item.lower().startswith(role.lower()[:20]):
                continue
            current["items"].append({
                "text": item[:220],
                "kind": current["kind"],
                "section": current["name"],
                "terms": terms,
                "years": int(years.group(1)) if years else None,
                "degree": bool(DEGREE.search(item)),
                "words": _words(item),
            })
    out = [s for s in sections if s["items"] and s["kind"] != "ignore"]
    return {"role": role, "sections": out}


# --------------------------------------------------------------------------- match
WEIGHT = {"must": 3, "resp": 2, "nice": 1}
COVER = {"covered": 1.0, "partial": 0.5, "missing": 0.0}


def _status(item, resume):
    if item["terms"]:
        have = [t for t in item["terms"] if t in resume["terms"]]
        if len(have) == len(item["terms"]):
            return "covered", have
        return ("partial", have) if have else ("missing", [])
    words = item["words"]
    if not words:
        return "covered", []
    hits = [w for w in words if w in resume["terms"] or any(w in l.lower() for l in resume["lines"])]
    ratio = len(hits) / len(words)
    return ("covered" if ratio >= 0.6 else "partial" if ratio >= 0.3 else "missing"), hits


def score_match(resume, jd_sections):
    rows, total_w, got_w = [], 0.0, 0.0
    for sec in jd_sections:
        sec_w = sec_got = 0.0
        items = []
        for item in sec["items"]:
            status, have = _status(item, resume)
            w = WEIGHT.get(item["kind"], 2)
            total_w += w
            got_w += w * COVER[status]
            sec_w += w
            sec_got += w * COVER[status]
            items.append({**item, "status": status, "have": have})
        rows.append({"name": sec["name"], "kind": sec["kind"], "items": items,
                     "total": len(items),
                     "covered": sum(1 for i in items if i["status"] == "covered"),
                     "partial": sum(1 for i in items if i["status"] == "partial"),
                     "score": round(100 * sec_got / sec_w) if sec_w else None})
    score = round(100 * got_w / total_w) if total_w else None
    return {"score": score, "sections": rows,
            "counts": {"total": sum(r["total"] for r in rows),
                       "covered": sum(r["covered"] for r in rows),
                       "partial": sum(r["partial"] for r in rows),
                       "missing": sum(r["total"] - r["covered"] - r["partial"] for r in rows)}}
# --------------------------------------------------------------------------- resume quality
ACTION_VERBS = set("""built build building developed develop designed design implemented implement
created create led lead leading managed manage automated automate analysed analyzed analyse analyze
optimised optimized optimize reduced reduce increased increase improved improve deployed deploy
launched launch wrote write written delivered deliver migrated migrate integrated integrate tested test
trained train shipped ship maintained maintain architected architect scaled scale debugged debug
refactored refactor collaborated collaborate mentored mentor engineered engineer configured configure
monitored monitor processed process visualised visualized visualize cleaned clean evaluated evaluate
researched research fixed fix documented document supported support handled handle ran run reviewed review
coordinated coordinate drafted draft prepared prepare owned own drove drive presented present planned plan
audited audit validated validate verified verify troubleshot troubleshoot resolved resolve
spearheaded initiated introduced streamlined cut saved grew raised secured negotiated""".split())

WEAK = {"responsible for": "Owned", "worked on": "Built", "helped with": "Supported",
        "helped in": "Supported", "involved in": "Contributed to", "assisted in": "Supported",
        "duties included": "Delivered", "was tasked with": "Owned", "participated in": "Contributed to",
        "part of a team that": "Delivered"}


def bullet_score(n, act, quant, weak, long_):
    if not n:
        return 0
    s = 100 * (0.45 * act / n + 0.40 * min(1, quant / max(1, n) / 0.5) + 0.15 * (1 - weak / n))
    return max(0, min(100, round(s - 5 * long_)))


def check_bullets(bl):
    n = len(bl)
    act = sum(1 for b in bl if b.split()[0].lower().strip(",.:") in ACTION_VERBS)
    quant = sum(1 for b in bl if re.search(r"\d", b))
    weak = [b for b in bl if any(w in b.lower() for w in WEAK)]
    long_ = [b for b in bl if len(b.split()) > 30]
    return {"count": n, "action_verb": act, "quantified": quant, "weak": weak, "long": long_,
            "score": bullet_score(n, act, quant, len(weak), len(long_))}


def check_resume(r):
    contact = {"email": r["email"], "phone": r["phone"], "linkedin": r["linkedin"], "github": r["github"]}
    c_score = 30 * contact["email"] + 25 * contact["phone"] + 20 * contact["linkedin"] + 15 * contact["github"] + (10 if URL.search(r["text"]) else 0)
    c_score = min(100, c_score)
    sec = r["sections"]
    have_exp = "experience" in sec or "projects" in sec
    s_score = round(100 * (0.35 * ("experience" in sec) + 0.20 * ("education" in sec)
                           + 0.20 * ("skills" in sec) + 0.15 * have_exp
                           + 0.10 * ("summary" in sec or "summary" in r["text"].lower()[:600])))
    b = check_bullets(r["bullets"])
    f_score, notes = 100, []
    w = r["words"]
    if w < 120:
        f_score -= 50; notes.append(f"Only {w} words of text were read. That is very short for a resume.")
    elif w > 900:
        f_score -= 25; notes.append(f"{w} words is long for an early-career resume. One page, about 350 to 700 words, reads better.")
    if re.search(r"[\u2610\u25a1\ufffd]", r["text"]):
        f_score -= 15; notes.append("Some characters could not be read (icons or an unusual font). Plain text and standard bullets are safer.")
    return {"contact": {**contact, "score": c_score}, "sections": s_score, "bullets": b,
            "format": {"score": max(0, f_score), "notes": notes, "words": w},
            "quality": round(0.20 * c_score + 0.25 * s_score + 0.40 * b["score"] + 0.15 * max(0, f_score))}


# --------------------------------------------------------------------------- fixes
WORD_UP = {"fastapi": "FastAPI", "pytorch": "PyTorch", "tensorflow": "TensorFlow",
           "javascript": "JavaScript", "typescript": "TypeScript", "github": "GitHub", "gitlab": "GitLab",
           "postgresql": "PostgreSQL", "postgres": "Postgres", "mysql": "MySQL", "mongodb": "MongoDB",
           "node.js": "Node.js", "next.js": "Next.js", "scikit-learn": "Scikit-learn", "power bi": "Power BI",
           "hugging face": "Hugging Face", "spring boot": "Spring Boot", "a/b testing": "A/B testing",
           "api": "API", "apis": "APIs", "aws": "AWS", "gcp": "GCP", "sql": "SQL", "nlp": "NLP",
           "llm": "LLM", "rag": "RAG", "etl": "ETL", "elt": "ELT", "ci/cd": "CI/CD", "html": "HTML",
           "css": "CSS", "crm": "CRM", "seo": "SEO", "ml": "ML", "ui": "UI", "ux": "UX", "bi": "BI",
           "gst": "GST", "api testing": "API testing"}


def pretty(term):
    if term in WORD_UP:
        return WORD_UP[term]
    return " ".join(WORD_UP.get(w, w.capitalize()) for w in term.split())


def _rewrite(bullet):
    b = bullet.strip()
    low = b.lower()
    for weak, verb in WEAK.items():
        if low.startswith(weak):
            rest = b[len(weak):].lstrip()
            return f"{verb} {rest[0].lower() + rest[1:] if rest else ''}".strip()
    first = b.split()[0].strip(",.:").lower() if b.split() else ""
    if first and first not in ACTION_VERBS and not first[0].isupper():
        return "Built " + b[0].lower() + b[1:]
    return b


def build_fixes(r, quality, match):
    """Every candidate fix, each with the points it would add to the score and the exact
    words to add. Sorted by impact, the top three are what the page shows."""
    fixes = []
    match_w = 0.65 if match and match["score"] is not None else 0.0
    q_w = 0.35 if match_w else 1.0
    total_w = sum(WEIGHT.get(i["kind"], 2) for s in (match["sections"] if match else []) for i in s["items"]) or 1

    # 1. must-have terms the resume never mentions, grouped by where the job post asks
    if match:
        gaps = []
        for sec in match["sections"]:
            for item in sec["items"]:
                if item["kind"] == "must" and item["status"] != "covered" and item["terms"]:
                    for t in item["terms"]:
                        if t not in r["terms"] and t not in [g["term"] for g in gaps]:
                            gaps.append({"term": t, "item": item["text"], "w": WEIGHT["must"]})
        if gaps:
            items_hit = {}
            for sec in match["sections"]:
                for item in sec["items"]:
                    if item["status"] != "covered" and item["terms"] and any(t not in r["terms"] for t in item["terms"]):
                        items_hit[item["text"]] = (WEIGHT.get(item["kind"], 2), 1 - COVER[item["status"]])
            impact = round(match_w * 100 * sum(w * gap for w, gap in items_hit.values()) / total_w)
            SOFT_CATS = ("soft", "process", "business", "product")
            soft = [pretty(g["term"]) for g in gaps if TERMS.get(g["term"], ("", []))[0] in SOFT_CATS]
            hard = [g for g in gaps if TERMS.get(g["term"], ("", []))[0] not in SOFT_CATS]
            if hard:
                gaps = hard
            cat = TERMS.get(gaps[0]["term"], ("backend", []))[0]
            terms = [pretty(g["term"]) for g in gaps][:6]
            what = {"cloud": "service", "data": "dashboard", "ml": "model", "testing": "suite",
                    "product": "feature", "business": "process"}.get(cat, "project")
            use = terms[:1] if cat in ("cloud", "business", "product", "soft") else terms[:2]
            bullet = BULLET_TEMPLATE.get(cat, "Used {terms} on a {what}").format(
                terms=", ".join(use), what=what)
            fixes.append({
                "kind": "skill",
                "title": f"The job post asks for {len(terms)} thing{'s' if len(terms) > 1 else ''} your resume never mentions",
                "why": "Asked for here: " + "; ".join(f"\u201c{t}\u201d" for t in dict.fromkeys(g["item"][:110] for g in gaps))[:300],
                "impact": impact,
                "add": "Skills line: " + ", ".join(terms),
                "add2": bullet,
                "note": "Only add what you have actually used. If you have not, build one small project with it first, then add it."
                        + (f" For {', '.join(soft)}, show it in a bullet instead of the skills line." if soft else ""),
            })

    # 2. missing headings
    missing = [s for s in ("experience", "education", "skills") if s not in r["sections"]]
    if missing:
        delta = q_w * 0.25 * (100 - quality["sections"])
        fixes.append({
            "kind": "section",
            "title": "Add the " + ", ".join(m.title() for m in missing) + " heading" + ("s" if len(missing) > 1 else "") + " a parser can find",
            "why": "Software looks for plain headings. If it cannot find one, the content under it may not be read at all.",
            "impact": round(delta),
            "add": " / ".join(m.title() for m in missing) + "  (plain line, bold, no icons or text boxes)",
            "add2": None,
            "note": "Use the same words every ATS expects: Experience, Education, Skills.",
        })

    # 3. bullets: numbers
    b = quality["bullets"]
    if b["count"]:
        need = max(0, int(0.5 * b["count"] + 0.5) - b["quantified"])
        if need:
            new = bullet_score(b["count"], b["action_verb"], b["quantified"] + need, len(b["weak"]), len(b["long"]))
            bare = [x for x in r["bullets"] if not re.search(r"\d", x)][:2]
            fixes.append({
                "kind": "quantify",
                "title": f"Put a number in {need} more bullet{'s' if need > 1 else ''}",
                "why": "Bullets with a number are the ones a recruiter stops on. Most bullets here have none.",
                "impact": round(q_w * 0.40 * (new - b["score"])),
                "add": (bare[0][:150] if bare else ""),
                "add2": None,
                "note": "Use the real figure: people served, % faster, rows processed, rupees saved. If you do not know it, estimate low and say \u201cabout\u201d.",
                "examples": bare,
            })
        # 4. weak phrasing
        if b["weak"]:
            weak = b["weak"][0]
            fixes.append({
                "kind": "weak",
                "title": "Rewrite the weakest bullet so it says what you did",
                "why": "\u201cResponsible for\u201d and \u201cworked on\u201d describe a duty, not a result.",
                "impact": round(q_w * 0.40 * (bullet_score(b["count"], b["action_verb"], b["quantified"], len(b["weak"]) - 1, len(b["long"])) - b["score"])),
                "add": _rewrite(weak)[:180],
                "add2": None,
                "note": "Then add what changed because of it.",
                "before": weak[:180],
            })
        # 5. action verbs
        if b["action_verb"] < b["count"] * 0.6:
            need = int(0.6 * b["count"] + 0.5) - b["action_verb"]
            new = bullet_score(b["count"], b["action_verb"] + need, b["quantified"], len(b["weak"]), len(b["long"]))
            fixes.append({
                "kind": "verb",
                "title": f"Start {need} more bullet{'s' if need > 1 else ''} with a verb",
                "why": "Built, Reduced, Automated, Led. A verb first reads as something you did.",
                "impact": round(q_w * 0.45 * (new - b["score"])),
                "add": "Built, Reduced, Automated, Led, Shipped, Cut",
                "add2": None,
                "note": "Swap the first word only, keep the rest of the sentence.",
            })
        if b["long"]:
            fixes.append({
                "kind": "long",
                "title": f"Split the {len(b['long'])} bullet{'s' if len(b['long']) > 1 else ''} over 30 words",
                "why": "Long bullets get skimmed and the result gets lost in the middle.",
                "impact": round(q_w * 5 * len(b["long"])),
                "add": "One bullet, one result, under 25 words.",
                "add2": None,
                "note": "If a bullet has two results, make it two bullets.",
            })

    # 6. contact
    c = quality["contact"]
    miss = [k for k in ("email", "phone", "linkedin", "github") if not c[k]]
    if miss:
        delta = q_w * 0.20 * (100 - c["score"])
        fixes.append({
            "kind": "contact",
            "title": "Complete the contact line at the top",
            "why": "Missing: " + ", ".join(miss) + ". A recruiter who cannot reach you in one click often does not try twice.",
            "impact": round(delta),
            "add": "Your Name | you@example.com | +91 98765 43210 | linkedin.com/in/your-name | github.com/your-name",
            "add2": None,
            "note": "One line, under your name, plain text.",
        })

    # 7. length / format
    f = quality["format"]
    if f["score"] < 100 and f["notes"]:
        fixes.append({
            "kind": "format",
            "title": "Fix the length",
            "why": f["notes"][0],
            "impact": round(q_w * 0.15 * (100 - f["score"])),
            "add": "One page, 350 to 700 words, 10.5 to 11 pt, single column.",
            "add2": None,
            "note": "Two columns and tables are the usual reason a parser reads a resume out of order.",
        })

    # 8. the line a recruiter reads first
    if match and match["sections"]:
        must = list(dict.fromkeys(t for s in match["sections"] for i in s["items"] if i["kind"] == "must"
                                  for t in i["terms"] if t in r["terms"]))
        if must:
            pair = " and ".join(pretty(t) for t in must[:2])
            fixes.append({
                "kind": "summary",
                "title": "Make your first line answer this job post",
                "why": "The summary is the only sentence read before the decision to keep reading.",
                "impact": 2,
                "add": (f"{pair} work with one shipped project, looking for a "
                        f"{(match.get('role') or 'role').lower()} where I can build more."),
                "add2": None,
                "note": "Swap in your own year, stack and target role. One line, no adjectives you cannot prove.",
            })

    fixes.sort(key=lambda x: -x["impact"])
    return fixes


def analyze(resume_text, jd_text="", pages=None):
    r = parse_resume(resume_text)
    r["pages"] = pages
    quality = check_resume(r)
    job = parse_job(jd_text) if (jd_text or "").strip() else {"role": None, "sections": []}
    jd_note = None
    if job["sections"] and sum(len(s["items"]) for s in job["sections"]) < 2:
        jd_note = ("That job post did not give us enough to compare against. Paste the whole posting, "
                   "including the Requirements and Responsibilities sections.")
        job["sections"] = []
    match = score_match(r, job["sections"]) if job["sections"] else None
    if match:
        match["role"] = job["role"]
    overall = round(0.65 * match["score"] + 0.35 * quality["quality"]) if match and match["score"] is not None else quality["quality"]
    fixes = build_fixes(r, quality, match)
    return {
        "overall": overall,
        "match": match,
        "quality": quality["quality"],
        "contact": quality["contact"],
        "sections": quality["sections"],
        "bullets": quality["bullets"],
        "format": quality["format"],
        "fixes": fixes[:3],
        "all_fixes": fixes,
        "role": job["role"],
        "jd_note": jd_note,
        "stats": {"words": r["words"], "pages": pages, "bullets": len(r["bullets"])},
        "disclaimer": DISCLAIMER,
    }
