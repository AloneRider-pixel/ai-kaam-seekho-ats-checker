"""Web version: upload a resume (PDF or pasted text), paste a job description, get an estimate.
Nothing is stored: the file is read in memory and dropped after the response."""
import os
from flask import Flask, render_template, request
import ats_core as core
from samples import SAMPLE_RESUME, SAMPLE_JD

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2 MB


@app.route("/", methods=["GET", "POST"])
def index():
    result = error = None
    if request.method == "POST":
        text, pages = request.form.get("resume_text", ""), None
        f = request.files.get("resume_pdf")
        if f and f.filename:
            if not f.filename.lower().endswith(".pdf"):
                error = "Upload a PDF, or paste the text."
            else:
                try:
                    text, pages = core.read_pdf(f.read())
                except Exception:
                    error = "Could not read that PDF. Paste the text instead."
        if not error and len(text.split()) < 20:
            error = "Add your resume (PDF or pasted text)."
        if not error:
            result = core.analyze(text, request.form.get("jd", ""), pages)
    return render_template("index.html", result=result, error=error, jd=request.form.get("jd", ""), resume_text=request.form.get("resume_text", ""), sample_resume=SAMPLE_RESUME, sample_jd=SAMPLE_JD)


@app.errorhandler(413)
def too_big(_):
    return render_template("index.html", result=None, error="File too large (max 2 MB).", jd="", resume_text="", sample_resume=SAMPLE_RESUME, sample_jd=SAMPLE_JD), 413


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
