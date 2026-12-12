#!/usr/bin/env python3
"""Command line version of the ATS checker.

    python ats_checker.py resume.pdf job_post.txt
    python ats_checker.py resume.pdf job_post.txt --json

Prints the same three fixes the web page shows. An estimate, not any company's real ATS.
"""
import argparse
import json
import sys
from pathlib import Path

import ats_core as core


def main():
    ap = argparse.ArgumentParser(description="Estimate how well a resume matches a job post. Not a real ATS.")
    ap.add_argument("resume", help="resume as .pdf, .docx or .txt")
    ap.add_argument("jd", nargs="?", help="job post as .txt")
    ap.add_argument("--json", action="store_true", help="print the full result as JSON")
    a = ap.parse_args()

    path = Path(a.resume)
    text, pages, err = core.read_document(path.read_bytes(), path.name)
    if err:
        sys.exit(err)
    jd = Path(a.jd).read_text(encoding="utf-8", errors="ignore") if a.jd else ""
    r = core.analyze(text, jd, pages)

    if a.json:
        print(json.dumps(r, indent=2, default=str))
        return

    if r["match"]:
        print(f"\n{r['overall']}/100 overall   match {r['match']['score']}%   resume quality {r['quality']}")
        print(f"{r['match']['counts']['covered']} of {r['match']['counts']['total']} requirements covered\n")
        for s in r["match"]["sections"]:
            print(f"  {s['name'][:34]:<36} {s['score']:>3}%   {s['covered']}/{s['total']} covered")
    else:
        print(f"\n{r['overall']}/100 resume quality (no job post compared)")

    print("\nThe three changes that move the number most:")
    for i, f in enumerate(r["fixes"], 1):
        print(f"\n {i}. {f['title']}  (+{f['impact']} pts)")
        print(f"    {f['why']}")
        print(f"    add: {f['add']}")
        if f.get("add2"):
            print(f"    and: {f['add2']}")
    print("\n" + r["disclaimer"] + "\n")


if __name__ == "__main__":
    main()
