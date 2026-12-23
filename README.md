# DocuMind — AI Document Chatbot

A full-stack document question-answering chatbot using React, FastAPI, LlamaIndex, Hugging Face embeddings and Groq.

## Features
- Upload PDF, DOCX and TXT documents (15 MB limit).
- Create a separate in-memory RAG session for each uploaded document.
- Ask questions about the uploaded document.
- React chat UI with loading and error states.
- FastAPI Swagger docs at `/docs`.

## Requirements
- Python 3.10–3.12 recommended.
- Node.js 18+ and npm.
- A Groq API key.

## 1. Backend setup (Windows PowerShell)

Open a terminal in the project root:

```powershell
cd backend
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `backend/.env` and replace the placeholder with your NEW Groq API key.

If PowerShell blocks virtual environment activation, run this once in that terminal:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

Start the API from the `backend` folder:
```powershell
uvicorn app.main:app --reload
```

Test:
- API: http://localhost:8000
- Swagger: http://localhost:8000/docs
- Health: http://localhost:8000/health

## 2. Frontend setup

Open a SECOND terminal in the project root:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL printed in the terminal, usually http://localhost:5173.

## 3. How to use
1. Start backend first.
2. Start frontend.
3. Open http://localhost:5173.
4. Upload a PDF, DOCX or TXT file.
5. Wait for indexing to finish.
6. Ask questions about that document.

## API
- `GET /` — API status
- `GET /health` — health check
- `POST /upload` — multipart form field named `file`
- `POST /chat` — JSON: `{"session_id":"...","question":"..."}`
- `DELETE /session/{session_id}` — delete session and uploaded file

## Important limitations
This is a local development starter, not production-ready:
- Session indexes are stored in process memory and are lost when the backend restarts.
- No login/authentication or per-user authorization is included.
- Uploaded files are stored locally in `backend/uploads`.
- Add persistent vector storage, authentication, rate limiting, malware scanning, and secure deployment settings before public deployment.
- The first Hugging Face model load downloads model files and may take time.
- Never commit `.env` or expose your Groq key in frontend code.
