# PyTraceAI

Open-source Python runtime debugging. When your program hits an unhandled
exception, PyTraceAI redacts secrets, sends a report to your own backend,
looks up official documentation and prints a diagnosis from Gemini.

```
SDK -> FastAPI -> exact cache -> semantic cache -> documentation search -> Gemini
```

## Run the backend (Windows PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env        # then put your Gemini key in .env
.\.venv\Scripts\python.exe -m app.rag.ingest
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

The first run downloads the embedding model.

## Use the SDK

Not on PyPI yet, so install it from this folder:

```powershell
python -m pip install -e .\sdk
```

```python
import pytraceai

pytraceai.start(backend_url="http://127.0.0.1:8000")
```

Options, privacy and troubleshooting: [sdk/README.md](sdk/README.md).

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Status |
| POST | `/api/v1/diagnose` | Store a report |
| GET | `/api/v1/reports/{id}` | Read a report |
| POST | `/api/v1/reports/{id}/diagnose` | Diagnose it (returns `sources`) |
| GET | `/api/v1/reports/{id}/diagnosis` | Read the diagnosis |

Set `PYTRACEAI_API_KEY` in the backend `.env` to require an `X-API-Key` header.
There is no rate limiting or user isolation, so do not expose the backend to the
internet as it is.

## Tests

```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest tests -v
cd ..\sdk;  python -m pytest tests -v     # needs: python -m pip install -e ".[dev,jupyter]"
```

Retrieval benchmark (after ingestion), from `backend`:
`.\.venv\Scripts\python.exe -m app.rag.evaluate`

The labelled set is small (14 queries), so read its numbers as a regression check,
not as production retrieval quality.

## Docker

```powershell
docker build -t pytraceai-backend .\backend
docker run -p 127.0.0.1:8000:8000 --env-file .\backend\.env -v pytraceai-data:/app/data -v pytraceai-chroma:/app/chroma-data-native pytraceai-backend
docker exec <container-id> python -m app.rag.ingest
```
