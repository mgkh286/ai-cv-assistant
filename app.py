from flask import Flask, render_template, request, jsonify, send_file
import io
import pdfplumber
import docx
from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

import os  # ✅ إضافة بسيطة لدعم Render PORT

app = Flask(__name__)


# =========================
# 1) قراءة نص السيرة من الملف
# =========================
def extract_text_from_file(file_storage):
    filename = file_storage.filename.lower()
    data = file_storage.read()

    # PDF
    if filename.endswith(".pdf"):
        text = ""
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text

    # DOCX
    if filename.endswith(".docx"):
        doc = docx.Document(io.BytesIO(data))
        return "\n".join([p.text for p in doc.paragraphs])

    # DOC أو TXT (محاولة القراءة كنص عادي)
    try:
        return data.decode("utf-8", errors="ignore")
    except Exception:
        return ""


# =========================
# 2) تحليل بسيط للسيرة الذاتية (بدون ذكاء اصطناعي)
# =========================
def simple_cv_analysis(text: str):
    text_lower = text.lower()
    word_count = len(text.split())
    issues = []
    suggestions = []
    sections = []

    # التحقق من وجود أقسام أساسية
    section_keywords = {
        "summary": ["summary", "objective", "ملخص", "هدف"],
        "experience": ["experience", "work history", "الخبرة", "الخبرات"],
        "education": ["education", "التعليم", "المؤهل"],
        "skills": ["skills", "المهارات"],
    }

    for section, keys in section_keywords.items():
        if any(k in text_lower for k in keys):
            sections.append(section)
        else:
            issues.append(f"Section '{section}' is missing.")
            suggestions.append(
                f"Add a clear '{section.title()}' section with bullet points and strong keywords."
            )

    # طول السيرة الذاتية
    if word_count < 200:
        issues.append("CV is too short.")
        suggestions.append(
            "Expand your CV to at least 1 page (300–500 words) with more details on roles and achievements."
        )
    elif word_count > 1200:
        issues.append("CV may be too long.")
        suggestions.append(
            "Consider reducing your CV to 1–2 pages by focusing on relevant experience and impact."
        )

    # كلمات مفتاحية عامة بسيطة
    ats_keywords = ["project", "management", "analysis", "communication", "team", "lead"]
    missing_keywords = [k for k in ats_keywords if k not in text_lower]
    if missing_keywords:
        suggestions.append(
            "Consider including more role-specific keywords (e.g., "
            + ", ".join(missing_keywords)
            + ") if they match your profile."
        )

    # درجة بسيطة
    base_score = 80
    penalty = min(len(issues) * 5, 40)
    ats_score = max(40, base_score - penalty)

    return {
        "word_count": word_count,
        "sections": sections,
        "issues": issues,
        "suggestions": suggestions,
        "ats_score": ats_score,
    }


# =========================
# 3) توليد نص سيرة ذاتية متوافقة مع ATS
# =========================
def generate_ats_friendly_cv(data: dict) -> str:
    name = data.get("name", "").strip()
    title = data.get("title", "").strip()
    summary = data.get("summary", "").strip()
    experience = data.get("experience", "").strip()
    education = data.get("education", "").strip()
    skills = data.get("skills", "").strip()
    languages = data.get("languages", "").strip()

    cv_lines = []

    if name:
        cv_lines.append(name.upper())
    if title:
        cv_lines.append(title)
    cv_lines.append("=" * 50)

    cv_lines.append("PROFESSIONAL SUMMARY")
    cv_lines.append(
        summary
        or "Results-driven professional with proven experience and strong problem-solving skills."
    )
    cv_lines.append("")

    cv_lines.append("EXPERIENCE")
    cv_lines.append(
        experience
        or "- Add your most recent role, responsibilities, and measurable achievements here."
    )
    cv_lines.append("")

    cv_lines.append("EDUCATION")
    cv_lines.append(
        education or "- List your highest degree, institution, and graduation year."
    )
    cv_lines.append("")

    cv_lines.append("SKILLS")
    if skills:
        for s in skills.split(","):
            s_clean = s.strip()
            if s_clean:
                cv_lines.append(f"- {s_clean}")
    else:
        cv_lines.extend(
            [
                "- Project management",
                "- Communication & teamwork",
                "- Problem solving",
            ]
        )
    cv_lines.append("")

    if languages:
        cv_lines.append("LANGUAGES")
        for lang in languages.split(","):
            l_clean = lang.strip()
            if l_clean:
                cv_lines.append(f"- {l_clean}")
        cv_lines.append("")

    return "\n".join(cv_lines)


# =========================
# 4) إنشاء PDF من النص
# =========================
def create_pdf_from_text(cv_text: str) -> bytes:
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    x = 40
    y = height - 50
    line_height = 14

    for line in cv_text.split("\n"):
        if y < 40:
            c.showPage()
            y = height - 50
        c.drawString(x, y, line)
        y -= line_height

    c.save()
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes


# =========================
# 5) Routes
# =========================
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/analyze-cv", methods=["POST"])
def analyze_cv():
    file = request.files.get("cv_file")
    if not file:
        return jsonify({"error": "No file uploaded."}), 400

    text = extract_text_from_file(file)
    if not text.strip():
        return jsonify({"error": "Could not read text from the file."}), 400

    result = simple_cv_analysis(text)
    return jsonify(result)


@app.route("/api/generate-cv", methods=["POST"])
def generate_cv():
    data = request.json or {}
    cv_text = generate_ats_friendly_cv(data)
    return jsonify({"cv_text": cv_text})


@app.route("/api/generate-cv-pdf", methods=["POST"])
def generate_cv_pdf():
    data = request.json or {}
    cv_text = generate_ats_friendly_cv(data)
    pdf_bytes = create_pdf_from_text(cv_text)

    return send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name="cv_generated.pdf",
    )


if __name__ == "__main__":
    # ✅ يدعم تشغيل Render تلقائيًا عبر PORT
    port = int(os.environ.get("PORT", 5000))
    # debug يبقى لك محليًا، وفي Render غالبًا ما راح ينفذ هذا السطر أصلاً لأن gunicorn يشغل app مباشرة
    app.run(host="0.0.0.0", port=port, debug=True)
