// سنة الفوتر
const yearSpan = document.getElementById("year");
if (yearSpan) {
  yearSpan.textContent = new Date().getFullYear();
}

/* Tabs */

const tabButtons = document.querySelectorAll(".tab-button");
const tabContents = document.querySelectorAll(".tab-content");

tabButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    const target = btn.getAttribute("data-tab");

    tabButtons.forEach((b) => b.classList.remove("active"));
    tabContents.forEach((c) => c.classList.remove("active"));

    btn.classList.add("active");
    document.getElementById("tab-" + target).classList.add("active");
  });
});

/* Analyze CV */

const analyzeForm = document.getElementById("analyzeForm");
const analyzeResultBox = document.getElementById("analyzeResult");
const wordCountSpan = document.getElementById("wordCount");
const atsScoreSpan = document.getElementById("atsScore");
const sectionsList = document.getElementById("sectionsList");
const issuesList = document.getElementById("issuesList");
const suggestionsList = document.getElementById("suggestionsList");

if (analyzeForm) {
  analyzeForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const fileInput = document.getElementById("cvFile");
    if (!fileInput.files.length) {
      alert("الرجاء اختيار ملف سيرة ذاتية أولاً.");
      return;
    }

    const formData = new FormData();
    formData.append("cv_file", fileInput.files[0]);

    try {
      wordCountSpan.textContent = "-";
      atsScoreSpan.textContent = "-";
      sectionsList.innerHTML = "";
      issuesList.innerHTML = "";
      suggestionsList.innerHTML = "";
      analyzeResultBox.classList.remove("hidden");
      atsScoreSpan.textContent = "…";

      const response = await fetch("/api/analyze-cv", {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        alert(data.error || "حدث خطأ أثناء تحليل السيرة الذاتية.");
        analyzeResultBox.classList.add("hidden");
        return;
      }

      wordCountSpan.textContent = data.word_count ?? "-";
      atsScoreSpan.textContent = data.ats_score ?? "-";

      (data.sections || []).forEach((sec) => {
        const li = document.createElement("li");
        li.textContent = sec;
        sectionsList.appendChild(li);
      });

      if ((data.issues || []).length === 0) {
        const li = document.createElement("li");
        li.textContent = "لا توجد ملاحظات حرجة تم اكتشافها في هذا التحليل التجريبي.";
        issuesList.appendChild(li);
      } else {
        data.issues.forEach((issue) => {
          const li = document.createElement("li");
          li.textContent = issue;
          issuesList.appendChild(li);
        });
      }

      if ((data.suggestions || []).length === 0) {
        const li = document.createElement("li");
        li.textContent = "يمكن تحسين السيرة الذاتية بإضافة مزيد من التفاصيل والإنجازات.";
        suggestionsList.appendChild(li);
      } else {
        data.suggestions.forEach((s) => {
          const li = document.createElement("li");
          li.textContent = s;
          suggestionsList.appendChild(li);
        });
      }
    } catch (err) {
      console.error(err);
      alert("حدث خطأ غير متوقع.");
      analyzeResultBox.classList.add("hidden");
    }
  });
}

/* Generate CV */

const generateForm = document.getElementById("generateForm");
const generatedWrapper = document.getElementById("generatedCvWrapper");
const generatedCvPre = document.getElementById("generatedCv");
const copyCvBtn = document.getElementById("copyCvBtn");
const downloadPdfBtn = document.getElementById("downloadPdfBtn");

if (generateForm) {
  generateForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const payload = {
      name: document.getElementById("name").value,
      title: document.getElementById("title").value,
      summary: document.getElementById("summary").value,
      experience: document.getElementById("experience").value,
      education: document.getElementById("education").value,
      skills: document.getElementById("skills").value,
      languages: document.getElementById("languages").value,
    };

    try {
      generatedWrapper.classList.remove("hidden");
      generatedCvPre.textContent = "Generating ATS-friendly CV text…";

      const response = await fetch("/api/generate-cv", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });

      const data = await response.json();
      generatedCvPre.textContent = data.cv_text || "No CV generated.";
    } catch (err) {
      console.error(err);
      alert("حدث خطأ أثناء توليد السيرة الذاتية.");
      generatedWrapper.classList.add("hidden");
    }
  });
}

/* Copy CV to clipboard */

if (copyCvBtn) {
  copyCvBtn.addEventListener("click", async () => {
    const text = generatedCvPre.textContent || "";
    if (!text.trim()) return;

    try {
      await navigator.clipboard.writeText(text);
      copyCvBtn.textContent = "تم النسخ ✓";
      setTimeout(() => {
        copyCvBtn.innerHTML = '<i class="fa-solid fa-copy"></i> نسخ النص';
      }, 2000);
    } catch (err) {
      console.error(err);
      alert("تعذر النسخ تلقائيًا، يمكنك النسخ يدويًا.");
    }
  });
}

/* Download CV as PDF */

if (downloadPdfBtn) {
  downloadPdfBtn.addEventListener("click", async () => {
    const payload = {
      name: document.getElementById("name").value,
      title: document.getElementById("title").value,
      summary: document.getElementById("summary").value,
      experience: document.getElementById("experience").value,
      education: document.getElementById("education").value,
      skills: document.getElementById("skills").value,
      languages: document.getElementById("languages").value,
    };

    try {
      const response = await fetch("/api/generate-cv-pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        alert(data.error || "حدث خطأ أثناء توليد ملف PDF.");
        return;
      }

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "cv_generated.pdf";
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error(err);
      alert("تعذر تحميل ملف PDF.");
    }
  });
}
