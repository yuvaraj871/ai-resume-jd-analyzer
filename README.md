# AI Resume & JD Match Analyzer

A FastAPI-powered web application that analyzes resumes against job descriptions using Google Gemini AI (with fallback local analysis when API key is unavailable).

## Features
- Candidate form with track selector (Data Analytics, Forward Deployed Engineer, Python Full Stack)
- PDF resume upload (max 5MB)
- Safe PDF text extraction (handles blank/scanned PDFs gracefully)
- Google Gemini API resume analysis returning structured JSON
- Excel storage (applicants.xlsx) with download
- Secure API key handling (backend only)

## Project Structure
```
.
├── backend/           # FastAPI server
│   ├── main.py       # Main API endpoints
│   └── .env.example  # Environment template
├── frontend/          # HTML/CSS/JS frontend
│   ├── index.html
│   ├── app.js
│   ├── style.css
│   └── config.js
├── applicants.xlsx   # Candidate data storage
├── requirements.txt  # Python dependencies
└── README.md
```

## Setup

### Backend
1. Install dependencies:
   ```bash
   pip install fastapi uvicorn python-dotenv google-genai pandas openpyxl python-multipart PyPDF2
   ```

2. Create `backend/.env` from `.env.example` and add your Gemini API key:
   ```
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

3. Run the server:
   ```bash
   uvicorn backend.main:app --reload --port 8001
   ```

   Or with a specific port:
   ```bash
   uvicorn backend.main:app --port 8000
   ```

### Frontend
Update `frontend/config.js` with your backend API URL, then open `frontend/index.html` in a browser, or serve via any static file server.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/analyze` | POST | Analyze resume against job description |
| `/candidates` | GET | Download all candidate data as Excel |
| `/health` | GET | Health check endpoint |

## Deployment

### Backend (FastAPI)
- Deploy to any cloud platform (Render, Railway, Vercel, etc.)
- Set `GEMINI_API_KEY` environment variable
- Use `--host 0.0.0.0 --port 8000` for production

### Frontend (Static)
- Deploy to Vercel, Netlify, Cloudflare Pages, or GitHub Pages
- Update `apiUrl` in `config.js` to point to your deployed backend

## Security Notes
- API key is kept in backend `.env` file - never exposed to frontend
- Consent checkbox must remain unticked by default
- Footer disclaimer required

## Submission Deliverables
- Live deployed URL (tested on mobile & desktop)
- GitHub repository (with README.md & .env.example - no real API keys)
- Sample applicants.xlsx with 3 test runs (Strong, Partial, Needs Upskilling)
- Short demo video (1-2 min) or screenshots