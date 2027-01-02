import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException

from .api.routes.diagnose import router as diagnose_router
from .database import init_db
from .middleware import MaxBodySizeMiddleware


load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def require_api_key(x_api_key: str = Header(default="")):
    expected = os.getenv("PYTRACEAI_API_KEY")

    if expected and not secrets.compare_digest(
        x_api_key.encode(), expected.encode()
    ):
        raise HTTPException(status_code=401, detail="Invalid API key.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="PyTraceAI API",
    description="Backend API for PyTraceAI exception reports",
    version="0.1.0",
    lifespan=lifespan
)

app.add_middleware(
    MaxBodySizeMiddleware,
    max_bytes=1024 * 1024
)

app.include_router(
    diagnose_router,
    prefix="/api/v1",
    dependencies=[Depends(require_api_key)]
)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "PyTraceAI API"
    }
