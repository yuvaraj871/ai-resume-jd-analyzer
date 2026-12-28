import os
import io
import uuid
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load API key from environment
API_KEY = os.getenv("GEMINI_API_KEY")

# Configure Gemini if API key is available
model = None
if API_KEY:
    try:
        from google import genai as gemini_genai
        gemini_genai.configure(api_key=API_KEY)
        model = gemini_genai.GenerativeModel('gemini-1.5-flash')
    except Exception as e:
        logger.warning(f"Could not configure Gemini: {e}")

app = FastAPI(title="AI Resume & JD Match Analyzer")

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Track selector definitions
TRACKS = {
    "data_analytics": {
        "name": "Data Analytics with AI",
        "required_skills": ["python", "pandas", "numpy", "sql", "excel", "power bi", "statistics", "data visualization", "machine learning", "tableau", "jupyter", "git", "prompt engineering"]
    },
    "fde": {
        "name": "Forward Deployed Engineer",
        "required_skills": ["python", "fastapi", "rest api", "sql", "data pipelines", "automation", "cloud", "docker", "kubernetes", "git", "llm", "ai", "backend development"]
    },
    "full_stack": {
        "name": "Python Full Stack",
        "required_skills": ["python", "fastapi", "flask", "django", "javascript", "react", "html", "css", "sql", "postgresql", "mongodb", "git", "api", "rest"]
    }
}

# Job descriptions for matching
JOB_DESCRIPTIONS = [
    {
        "title": "Data Analytics Intern - AI/ML",
        "company": "TechAI Solutions",
        "apply_url": "https://example.com/apply/analytics",
        "role": "data_analytics",
        "skills": ["python", "pandas", "numpy", "sql", "data analysis", "machine learning", "tableau"],
        "checked_on": datetime.now().strftime("%Y-%m-%d")
    },
    {
        "title": "FDE Intern - Infrastructure",
        "company": "CloudFirst Inc",
        "apply_url": "https://example.com/apply/fde",
        "role": "fde",
        "skills": ["python", "api", "cloud", "docker", "automation", "backend"],
        "checked_on": datetime.now().strftime("%Y-%m-%d")
    },
    {
        "title": "Full Stack Developer Intern",
        "company": "WebDev Studio",
        "apply_url": "https://example.com/apply/fullstack",
        "role": "full_stack",
        "skills": ["python", "javascript", "react", "sql", "api"],
        "checked_on": datetime.now().strftime("%Y-%m-%d")
    }
]

EXCEL_PATH = Path(__file__).parent.parent / "applicants.xlsx"


def extract_text_from_pdf(file_content: bytes) -> str:
    """Extract text from PDF file content."""
    try:
        import PyPDF2
        reader = PyPDF2.PdfReader(io.BytesIO(file_content))
        text = ""
        for page in reader.pages[:10]:  # Limit to 10 pages
            try:
                text += page.extract_text() or ""
            except Exception:
                continue
        return text.lower()
    except Exception as e:
        logger.warning(f"PDF extraction failed: {e}")
        return ""


def analyze_with_gemini(resume_text: str, track: str, job_description: str = None) -> Dict[str, Any]:
    """Use Gemini API to analyze resume vs job descriptions."""
    track_info = TRACKS.get(track, TRACKS["data_analytics"])

    # If custom JD provided, use it; otherwise use track's predefined skills
    if job_description and job_description.strip():
        skills_from_jd = extract_skills_from_jd(job_description)
        skills_str = ", ".join(skills_from_jd) if skills_from_jd else ", ".join(track_info["required_skills"])
        skills_to_match = skills_from_jd if skills_from_jd else track_info["required_skills"]
    else:
        skills_str = ", ".join(track_info["required_skills"])
        skills_to_match = track_info["required_skills"]

    resume_lower = resume_text.lower()
    matched_skills = []
    missing_skills = []

    for skill in skills_to_match:
        # Simple skill matching
        if skill.split()[0] in resume_lower or skill.lower() in resume_lower:
            matched_skills.append(skill)
        else:
            missing_skills.append(skill)

    # Calculate match score
    total_skills = len(skills_to_match)
    match_score = (len(matched_skills) / total_skills * 100) if total_skills > 0 else 0

    # Determine verdict based on score
    if match_score >= 70:
        verdict = "Strong Match"
    elif match_score >= 30:
        verdict = "Partial Match"
    else:
        verdict = "Needs Upskilling"

    # If API key is not configured, return local analysis
    if not API_KEY or not model:
        return {
            "match_score": round(match_score, 1),
            "verdict": verdict,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "strengths": [f"Found {len(matched_skills)} relevant skills"] if matched_skills else ["Some skills identified"],
            "tips": [f"Work on: {s}" for s in missing_skills[:3]] if missing_skills else ["Keep building on your strengths"]
        }

    # Use Gemini API with custom JD if provided
    prompt = f"""
Analyze this resume against the job description and return a structured JSON response.

Resume text: {resume_text[:5000]}

Job description: {job_description[:3000] if job_description else skills_str}

Required skills: {skills_str}

Return JSON with this exact structure:
{{
    "match_score": <0-100 float>,
    "verdict": "<Strong Match|Partial Match|Needs Upskilling>",
    "matched_skills": ["list of found skills"],
    "missing_skills": ["list of missing skills"],
    "strengths": ["bullet points about strong areas"],
    "tips": ["bullet points for improvement"]
}}

Be strict and accurate. Only return JSON, no extra text.
"""

    try:
        response = model.generate_content(prompt)
        import json
        import re as re_module
        json_match = re_module.search(r'\{[\s\S]*\}', response.text)
        if json_match:
            result = json.loads(json_match.group(0))
            return result
        else:
            return {
                "match_score": 0,
                "verdict": "Needs Upskilling",
                "matched_skills": [],
                "missing_skills": skills_to_match,
                "strengths": [],
                "tips": ["Could not parse resume content"]
            }
    except Exception as e:
        logger.error(f"Gemini analysis failed: {e}")
        return {
            "match_score": round(match_score, 1),
            "verdict": verdict,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "strengths": [f"Found {len(matched_skills)} relevant skills"],
            "tips": [f"Work on: {s}" for s in missing_skills[:3]]
        }


def extract_skills_from_jd(job_description: str) -> List[str]:
    """Extract potential skills from a job description."""
    common_skills = [
        "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
        "pandas", "numpy", "matplotlib", "seaborn", "scikit-learn", "tensorflow", "pytorch",
        "sql", "mysql", "postgresql", "mongodb", "redis", "sqlite",
        "html", "css", "react", "angular", "vue", "svelte",
        "fastapi", "flask", "django", "spring", "node.js", "express",
        "docker", "kubernetes", "ansible", "terraform", "aws", "azure", "gcp",
        "git", "github", "gitlab", "jira",
        "machine learning", "deep learning", "nlp", "computer vision",
        "data analysis", "data science", "analytics", "ai", "ml",
        "excel", "power bi", "tableau", "looker", "qlik",
        "api", "rest", "graphql", "microservices", "webhooks",
        "cloud", "devops", "ci/cd", "jenkins", "github actions"
    ]
    jd_lower = job_description.lower()
    found = []
    for skill in common_skills:
        if skill in jd_lower:
            found.append(skill)
    return found


def save_to_excel(data: Dict[str, Any]) -> None:
    """Save candidate data to Excel file."""
    df = None

    if EXCEL_PATH.exists():
        try:
            df = pd.read_excel(EXCEL_PATH)
        except Exception:
            df = pd.DataFrame()

    if df is None or len(df) == 0:
        df = pd.DataFrame(columns=[
            "timestamp", "name", "email", "phone", "passout_year",
            "track", "match_score", "verdict", "matched_skills",
            "missing_skills", "strengths", "tips", "resume_filename"
        ])

    new_row = {
        "timestamp": data.get("timestamp", datetime.now().isoformat()),
        "name": data["name"],
        "email": data["email"],
        "phone": data["phone"],
        "passout_year": data["passout_year"],
        "track": data["track"],
        "match_score": data.get("match_score", 0),
        "verdict": data.get("verdict", "Needs Upskilling"),
        "matched_skills": ", ".join(data.get("matched_skills", [])),
        "missing_skills": ", ".join(data.get("missing_skills", [])),
        "strengths": "; ".join(data.get("strengths", [])),
        "tips": "; ".join(data.get("tips", [])),
        "resume_filename": data.get("resume_filename", "N/A")
    }

    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    df.to_excel(EXCEL_PATH, index=False)


@app.post("/analyze")
async def analyze_resume(
    name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    passout_year: int = Form(...),
    track: str = Form(...),
    job_description: str = Form(None),
    consent: bool = Form(False),
    intern_interest: bool = Form(False),
    resume: Optional[UploadFile] = File(None)
):
    """Main endpoint for resume analysis."""
    try:
        # Validate track
        if track not in TRACKS:
            raise HTTPException(status_code=400, detail="Invalid track selected")

        resume_text = ""
        resume_filename = "N/A"

        if resume:
            if resume.size > 5 * 1024 * 1024:
                raise HTTPException(status_code=400, detail="Resume must be 5MB or less")

            if resume.content_type != "application/pdf":
                raise HTTPException(status_code=400, detail="Only PDF files accepted")

            content = await resume.read()
            resume_text = extract_text_from_pdf(content)
            resume_filename = f"{uuid.uuid4().hex}.pdf"

        # Analyze with Gemini (with optional custom JD)
        analysis = analyze_with_gemini(resume_text, track, job_description)

        # Prepare response
        result = {
            "status": "success",
            "message": "Analysis complete",
            "match_score": analysis["match_score"],
            "verdict": analysis["verdict"],
            "matched_skills": analysis["matched_skills"],
            "missing_skills": analysis["missing_skills"],
            "strengths": analysis["strengths"],
            "tips": analysis["tips"],
            "track": TRACKS[track]["name"],
            "job_description_used": bool(job_description and job_description.strip()),
            "resume_text_preview": resume_text[:500] if resume_text else ""
        }

        # Save to Excel
        excel_data = {
            "name": name,
            "email": email,
            "phone": phone,
            "passout_year": passout_year,
            "track": track,
            "match_score": analysis["match_score"],
            "verdict": analysis["verdict"],
            "matched_skills": analysis["matched_skills"],
            "missing_skills": analysis["missing_skills"],
            "strengths": analysis["strengths"],
            "tips": analysis["tips"],
            "resume_filename": resume_filename,
            "timestamp": datetime.now().isoformat()
        }
        save_to_excel(excel_data)

        return JSONResponse(content=result)

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Analysis error")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/candidates")
def get_candidates():
    """Download all candidate data as Excel."""
    if not EXCEL_PATH.exists():
        raise HTTPException(status_code=404, detail="No candidates found")

    try:
        df = pd.read_excel(EXCEL_PATH)
        output = io.BytesIO()
        df.to_excel(output, index=False, engine='openpyxl')
        output.seek(0)
        return Response(
            content=output.read(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=applicants.xlsx"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "api_key_configured": bool(API_KEY)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)