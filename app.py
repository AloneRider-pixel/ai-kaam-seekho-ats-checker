"""app.py - the web version of the AI Kaam Seekho ATS checker.

Upload a resume (PDF or .docx), paste the job post, get a section by section match, the
three changes that move the score most, and the exact words to add.

Nothing is stored: the file is read in memory and dropped when the response is sent.
Templates live at the repo root so the whole app is a flat set of files.
"""
import os
from pathlib import Path

from flask import Flask, render_template, request

import ats_core as core
from samples import SAMPLE_JD

BASE = Path(__file__).parent
app = Flask(__name__, template_folder=str(BASE))
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB


def _page(**kw):
    ctx = {"result": None, "error": None, "jd": "", "resume_text": "", "sample_jd": SAMPLE_JD,
           "sample": False, "filename": ""}
    ctx.update(kw)
    return render_template("index.html", **ctx)


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        if request.args.get("sample"):
            text, pages, _ = core.read_document((BASE / "sample_resume_full.pdf").read_bytes(), "sample.pdf")
            return _page(result=core.analyze(text, SAMPLE_JD, pages), jd=SAMPLE_JD,
                         sample=True, filename="sample_resume_full.pdf")
        return _page()

    jd = request.form.get("jd", "")
    text, pages, error, filename = "", None, None, ""
    upload = request.files.get("resume")
    if upload and upload.filename:
        filename = upload.filename
        data = upload.read()
        if len(data) > 4 * 1024 * 1024:
            error = "That file is over 4 MB. A resume PDF is usually under 500 KB."
        else:
            text, pages, error = core.read_document(data, filename)
    else:
        pasted = request.form.get("resume_text", "")
        if pasted.strip():
            text = pasted
            filename = "pasted text"

    if not error and len(text.split()) < 20:
        error = "Upload your resume as a PDF, or paste the text in the second box."
    if not error and len(jd.strip()) < 40:
        error = "Paste the job post too, including the requirements. Without it there is nothing to match against."

    result = core.analyze(text, jd, pages) if not error else None
    return _page(result=result, error=error, jd=jd, resume_text=request.form.get("resume_text", ""),
                 filename=filename)


@app.errorhandler(413)
def too_big(_):
    return _page(error="That file is over 5 MB. A resume PDF is usually under 500 KB."), 413


@app.route("/health")
def health():
    return {"ok": True, "version": "2.0"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
