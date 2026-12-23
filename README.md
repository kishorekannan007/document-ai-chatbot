# DocuMind — AI Document Chatbot

A React/Vite frontend and FastAPI backend for asking questions about PDF, DOCX,
and TXT documents. LlamaIndex handles document parsing, vector indexing, and
retrieval; Google Gemini provides hosted embeddings and Groq generates answers.
Python 3.10–3.12 is supported; Render is configured for Python 3.12.

## Backend setup (Windows PowerShell)

From the project root:

```powershell
cd C:\Users\USER\OneDrive\Documents\document-ai-chatbot\backend
py -3.10 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Set `GROQ_API_KEY` from Groq and `EMBEDDING_API_KEY` from Google AI Studio in
`backend\.env`. The default embedding model is
`gemini-embedding-2-preview`; `GROQ_MODEL` defaults to
`openai/gpt-oss-120b`. Keep `.env` private and never put provider keys in the
frontend. The Google key is passed to the LlamaIndex Google GenAI integration
as its API key; no local embedding model is downloaded.

Start the backend from the `backend` directory:

```powershell
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API is at `http://localhost:8000`; Swagger docs are at
`http://localhost:8000/docs`.

## Test upload and question answering

With the backend running and both API keys configured, create a small test file
and upload it:

```powershell
'DocuMind test fact: the project launch date is 17 May 2025.' | Set-Content -Encoding utf8 .\test-document.txt
$upload = curl.exe -sS -F "file=@test-document.txt" http://localhost:8000/upload | ConvertFrom-Json
$upload
```

Ask a question (this makes a real embedding request and a real Groq request):

```powershell
$body = @{ session_id = $upload.session_id; question = 'What is the project launch date?' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/chat -ContentType 'application/json' -Body $body
```

Delete the session and its uploaded file when finished:

```powershell
Invoke-RestMethod -Method Delete -Uri "http://localhost:8000/session/$($upload.session_id)"
Remove-Item .\test-document.txt
```

Supported API:

- `GET /` — API status
- `GET /health` — health check
- `POST /upload` — multipart upload, field named `file` (PDF, DOCX, TXT; 15 MB maximum)
- `POST /chat` — JSON: `{"session_id":"...","question":"..."}`
- `DELETE /session/{session_id}` — delete the session and uploaded file

## Frontend setup

In another PowerShell terminal:

```powershell
cd C:\Users\USER\OneDrive\Documents\document-ai-chatbot\frontend
npm install
$env:VITE_API_URL = 'http://localhost:8000'
npm run dev
```

Open the Vite URL (usually `http://localhost:5173`). In production, set
`VITE_API_URL` in the frontend deployment to the backend's public URL. Set the
backend's `FRONTEND_URL` to the frontend origin; `CORS_ORIGINS` may optionally
be used for a comma-separated allowlist and takes precedence.

## Embeddings, cost, and data handling

Embeddings use Google's LlamaIndex `GoogleGenAIEmbedding` integration. Create
an API key in Google AI Studio and set it as `EMBEDDING_API_KEY`. Google
provides a limited free tier for eligible models; paid pricing and quotas
depend on the selected model and can change, so check the current
[Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing) and model
availability before deployment. The configured default is a preview model and
may change; use `EMBEDDING_MODEL` to select a currently available embedding
model. Free-tier terms may allow submitted data to be used to improve Google's
products; review Google's current terms and do not send sensitive documents
unless the provider terms and your privacy requirements permit it.

Groq is used only for LLM response generation. The backend reports missing
keys as configuration errors and reports embedding and Groq request failures
instead of substituting fake answers.

## Render deployment

The repository includes `render.yaml`. Create a Render Blueprint from the
repository, or configure a Web Service with:

- **Root directory:** `backend`
- **Build command:** `pip install -r requirements.txt`
- **Start command:** `python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health check path:** `/health`
- **Environment:** `GROQ_API_KEY`, `EMBEDDING_API_KEY`, and `FRONTEND_URL`
  (set secrets in Render's environment UI); `GROQ_MODEL` and
  `EMBEDDING_MODEL` are set by `render.yaml` and can be overridden.

Set `FRONTEND_URL` to the exact deployed Vercel origin, without a trailing path.
Do not commit `.env` or paste secret keys into `render.yaml`.

## Runtime limitations

The backend no longer loads SentenceTransformers/PyTorch or downloads an
embedding model at startup. Embedding and LLM clients are created lazily and
cached once per process; uploaded documents are indexed once, then the
existing session index is reused for each question. This should substantially
reduce startup memory, but it does not guarantee operation under 512 MiB:
FastAPI, LlamaIndex, document parsing, concurrent requests, and in-memory
indexes still consume RAM. Limit upload size and the number/size of active
sessions, and monitor Render memory.

Sessions and vector indexes remain in process memory, and uploaded files are
on the instance's local filesystem. They are lost on restart/redeploy, and
sessions are not shared across multiple workers or instances. Render's local
filesystem is not durable by default. This demo has no authentication, so it
does not implement persistent per-user document storage; use authentication
and appropriately scoped durable storage before a multi-user production
deployment.
