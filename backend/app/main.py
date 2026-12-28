from fastapi import FastAPI

from .api.routes.diagnose import router as diagnose_router
from .middleware import MaxBodySizeMiddleware


app = FastAPI(
    title="PyTraceAI API",
    description="Backend API for PyTraceAI exception reports",
    version="0.1.0"
)

app.add_middleware(
    MaxBodySizeMiddleware,
    max_bytes=1024 * 1024
)

app.include_router(
    diagnose_router,
    prefix="/api/v1"
)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "PyTraceAI API"
    }