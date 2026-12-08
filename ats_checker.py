#!/usr/bin/env python3
"""ATS keyword checker: how well does a resume match a job description?

This is a keyword-match ESTIMATE. It is not any employer's real ATS.
Usage:  python ats_checker.py resume.pdf jd1.txt [jd2.txt ...] [--json]
"""
import argparse, json, re, sys
from pathlib import Path

# skill -> (weight, aliases). Weight 2 = core skill, 1 = nice to have.
# Edit this table to fit your field.
SKILLS = {
    "python": (2, ["python"]),
    "sql": (2, ["sql", "mysql", "postgresql", "postgres"]),
    "machine learning": (2, ["machine learning", "ml"]),
    "pandas": (1, ["pandas"]),
    "numpy": (1, ["numpy"]),
    "fastapi": (1, ["fastapi"]),
    "flask": (1, ["flask"]),
    "django": (1, ["django"]),
    "rest api": (1, ["rest api", "rest apis", "restful"]),
    "docker": (1, ["docker"]),
    "kubernetes": (1, ["kubernetes", "k8s"]),
    "aws": (1, ["aws", "amazon web services"]),
    "git": (1, ["git", "github"]),
    "pytest": (1, ["pytest"]),
    "javascript": (1, ["javascript"]),
    "react": (1, ["react", "reactjs"]),
    "tensorflow": (1, ["tensorflow"]),
    "pytorch": (1, ["pytorch"]),
}

def read_resume(path):
    p = Path(path)
    if p.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            sys.exit("Install pypdf first:  pip install pypdf")
        return " ".join(pg.extract_text() or "" for pg in PdfReader(str(p)).pages).lower()
    return p.read_text(encoding="utf-8", errors="ignore").lower()

def present(text, aliases):
    return any(re.search(rf"(?<![\w+#]){re.escape(a)}(?![\w+#])", text) for a in aliases)

def score(resume, jd):
    need = {s: w for s, (w, al) in SKILLS.items() if present(jd, al)}
    have = {s for s, (w, al) in SKILLS.items() if present(resume, al)}
    total = sum(need.values())
    got = sum(w for s, w in need.items() if s in have)
    missing = sorted((s for s in need if s not in have), key=lambda s: -need[s])
    return (round(100 * got / total) if total else 0), missing, sorted(need)

def main():
    ap = argparse.ArgumentParser(description="Keyword-match score of a resume against job descriptions (an estimate, not a real ATS).")
    ap.add_argument("resume", help="resume as .pdf or .txt")
    ap.add_argument("jds", nargs="+", help="one or more job description .txt files")
    ap.add_argument("--json", action="store_true", help="print JSON")
    a = ap.parse_args()
    resume = read_resume(a.resume)
    rows = []
    for f in a.jds:
        s, missing, need = score(resume, Path(f).read_text(encoding="utf-8", errors="ignore").lower())
        rows.append({"jd": f, "score": s, "missing": missing, "skills_in_jd": need})
    rows.sort(key=lambda r: -r["score"])
    if a.json:
        print(json.dumps(rows, indent=2)); return
    for r in rows:
        print(f"{r['score']:3d}/100  {Path(r['jd']).name:<18} missing: {', '.join(r['missing']) or '-'}")

if __name__ == "__main__":
    main()
