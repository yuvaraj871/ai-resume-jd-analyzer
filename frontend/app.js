// Main application logic
(function () {
  const cfg = window.APP_CONFIG;
  const $ = (id) => document.getElementById(id);
  const form = $("form"), statusEl = $("status"), button = form.querySelector("button");

  $("title").textContent = document.title = cfg.appName;
  $("contact").textContent = cfg.contactEmail || "contact@example.com";
  $("contact").href = "mailto:" + ($("contact").textContent || "contact@example.com");

  function formatSkills(skills) {
    if (!skills || !Array.isArray(skills) || skills.length === 0) return [];
    return skills.map(s => s.toLowerCase().trim()).filter(s => s.length > 0);
  }

  function showResults(data) {
    const analysisEl = $("analysis");
    analysisEl.innerHTML = "";

    const trackName = data.track || "Data Analytics with AI";

    // Match Score
    const scoreDiv = document.createElement("div");
    scoreDiv.className = "score-card";
    scoreDiv.innerHTML = `
      <div class="score-value">${Math.round(data.match_score)}%</div>
      <div class="score-label">Match Score</div>
      <div class="verdict ${data.verdict ? data.verdict.toLowerCase().replace(/\s+/g, '-') : 'needs-upskilling'}">
        ${data.verdict || "Needs Upskilling"}
      </div>
    `;
    analysisEl.appendChild(scoreDiv);

    // Matched Skills
    const matchedSkills = formatSkills(data.matched_skills);
    if (matchedSkills.length > 0) {
      const section = document.createElement("div");
      section.className = "skills-section";
      section.innerHTML = `<h4>Matched Skills</h4><ul>${matchedSkills.map(s => `<li>${s}</li>`).join("")}</ul>`;
      analysisEl.appendChild(section);
    }

    // Missing Skills
    const missingSkills = formatSkills(data.missing_skills);
    if (missingSkills.length > 0) {
      const section = document.createElement("div");
      section.className = "skills-section";
      section.innerHTML = `<h4>Skills to Develop</h4><ul>${missingSkills.map(s => `<li>${s}</li>`).join("")}</ul>`;
      analysisEl.appendChild(section);
    }

    // Strengths
    const strengths = data.strengths || [];
    if (strengths.length > 0) {
      const section = document.createElement("div");
      section.className = "tips-section";
      section.innerHTML = `<h4>Strengths</h4><ul>${strengths.map(s => `<li>${s}</li>`).join("")}</ul>`;
      analysisEl.appendChild(section);
    }

    // Tips
    const tips = data.tips || [];
    if (tips.length > 0) {
      const section = document.createElement("div");
      section.className = "tips-section";
      section.innerHTML = `<h4>Recommendations</h4><ul>${tips.map(s => `<li>${s}</li>`).join("")}</ul>`;
      analysisEl.appendChild(section);
    }

    // Show job matches indicator if custom JD was used
    if (data.job_description_used) {
      const jdIndicator = document.createElement("div");
      jdIndicator.className = "jd-indicator";
      jdIndicator.textContent = "Matched against custom job description";
      analysisEl.insertBefore(jdIndicator, analysisEl.firstChild);
    }

    // Show job matches
    $("matches").hidden = false;

    $("results").hidden = false;
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const formData = new FormData(form);
    const file = formData.get("resume");

    if (!cfg.apiUrl) {
      statusEl.textContent = "API URL not configured. Please update config.js.";
      return;
    }

    // Validate file
    if (file && file.type !== "application/pdf") {
      statusEl.textContent = "Please upload a PDF resume.";
      return;
    }

    if (file && file.size > 5 * 1024 * 1024) {
      statusEl.textContent = "Resume must be 5MB or less.";
      return;
    }

    button.disabled = true;
    statusEl.textContent = "Analyzing your resume with AI...";

    try {
      const payload = new FormData();
      payload.append("name", formData.get("name"));
      payload.append("email", formData.get("email"));
      payload.append("phone", formData.get("phone"));
      payload.append("passout_year", formData.get("passout_year"));
      payload.append("track", formData.get("track"));
      payload.append("job_description", formData.get("job_description") || "");
      payload.append("consent", formData.get("consent") === "on");
      payload.append("intern_interest", formData.get("intern_interest") === "on");
      if (file) payload.append("resume", file);

      const response = await fetch(`${cfg.apiUrl}/analyze`, {
        method: "POST",
        body: payload
      });

      if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || "Analysis failed");
      }

      const data = await response.json();
      showResults(data);
      statusEl.textContent = "Analysis complete!";
    } catch (err) {
      console.error(err);
      statusEl.textContent = err.message || "Something went wrong. Please try again.";
      $("results").hidden = true;
      $("matches").hidden = true;
    } finally {
      button.disabled = false;
    }
  });

  // Download Excel button
  $("download-btn").addEventListener("click", async () => {
    try {
      const response = await fetch(`${cfg.apiUrl}/candidates`);
      if (response.ok) {
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "applicants.xlsx";
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
      } else {
        throw new Error("Could not download Excel file");
      }
    } catch (err) {
      statusEl.textContent = "Could not download Excel: " + err.message;
    }
  });
})();