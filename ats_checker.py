#!/usr/bin/env python3
"""ATS checker CLI: keyword match + resume structure/bullet checks. An ESTIMATE, not a real ATS.
Usage:  python ats_checker.py resume.pdf jd1.txt [jd2.txt ...] [--json] [--report]
"""
import argparse, json, sys
from pathlib import Path
import ats_core as core


def load_resume(path):
    p = Path(path)
    if p.suffix.lower() == ".pdf":
        try:
            return core.read_pdf(p.read_bytes())
        except ImportError:
            sys.exit("Install pypdf first:  pip install pypdf")
    return p.read_text(encoding="utf-8", errors="ignore"), None


def main():
    ap = argparse.ArgumentParser(description="Keyword + structure estimate of a resume against job descriptions (not a real ATS).")
    ap.add_argument("resume", help="resume as .pdf or .txt")
    ap.add_argument("jds", nargs="*", help="job description .txt files")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--report", action="store_true", help="full report: sections, bullets, format, fixes")
    a = ap.parse_args()
    text, pages = load_resume(a.resume)
    jds = a.jds or [None]
    rows = []
    for f in jds:
        jd = Path(f).read_text(encoding="utf-8", errors="ignore") if f else ""
        r = core.analyze(text, jd, pages); r["jd"] = f; rows.append(r)
    rows.sort(key=lambda r: -(r["keyword"]["score"] if r["keyword"] and r["keyword"]["score"] is not None else r["overall"]))
    if a.json:
        print(json.dumps(rows, indent=2)); return
    for r in rows:
        k = r["keyword"]
        if k:
            print(f"{k['score']:3d}/100  {Path(r['jd']).name:<22} missing: {', '.join(k['missing']) or '-'}")
    if a.report or not any(r["keyword"] for r in rows):
        r = rows[0]
        print(f"\nResume quality {r['quality']}/100 | contact {r['contact']['score']} | sections {r['sections']['score']} | bullets {r['bullets']['score']} | format {r['format']['score']}")
        print(f"Sections found: {', '.join(r['sections']['found']) or 'none'}")
        for i, fx in enumerate(r["fixes"], 1): print(f" {i}. {fx}")
        print("\n" + r["disclaimer"])


if __name__ == "__main__":
    main()
