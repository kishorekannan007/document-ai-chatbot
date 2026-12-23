import os
import uuid
import shutil
from pathlib import Path
from typing import Dict, Any

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.rag_engine import create_document_index, get_document_response

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Document AI Chatbot", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Demo-only in-memory sessions. They reset when the backend restarts.
sessions: Dict[str, Dict[str, Any]] = {}
ALLOWED_EXTENSIONS = {".txt", ".pdf", ".docx"}
MAX_FILE_SIZE = 15 * 1024 * 1024  # 15 MB

class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1, max_length=2000)

@app.get("/")
def root():
    return {"message": "Document AI Chatbot API is running", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    original_name = Path(file.filename or "document").name
    extension = Path(original_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, "Supported formats: PDF, DOCX and TXT.")

    session_id = str(uuid.uuid4())
    safe_path = UPLOAD_DIR / f"{session_id}{extension}"

    try:
        content = await file.read()
        if not content:
            raise HTTPException(400, "The uploaded file is empty.")
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(413, "Maximum upload size is 15 MB.")
        safe_path.write_bytes(content)

        index = create_document_index(str(safe_path))
        sessions[session_id] = {
            "index": index,
            "filename": original_name,
            "path": str(safe_path),
        }
        return {
            "message": "Document uploaded and indexed successfully.",
            "session_id": session_id,
            "filename": original_name,
        }
    except HTTPException:
        safe_path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        safe_path.unlink(missing_ok=True)
        raise HTTPException(500, f"Could not process document: {exc}") from exc
    finally:
        await file.close()

@app.post("/chat")
def chat(request: ChatRequest):
    session = sessions.get(request.session_id)
    if not session:
        raise HTTPException(404, "Document session not found. Upload the document again.")
    try:
        response = get_document_response(session["index"], request.question)
        return {
            "question": request.question,
            "answer": str(response),
            "filename": session["filename"],
        }
    except Exception as exc:
        raise HTTPException(500, f"Could not generate an answer: {exc}") from exc

@app.delete("/session/{session_id}")
def delete_session(session_id: str):
    session = sessions.pop(session_id, None)
    if not session:
        raise HTTPException(404, "Session not found.")
    Path(session["path"]).unlink(missing_ok=True)
    return {"message": "Session deleted."}
