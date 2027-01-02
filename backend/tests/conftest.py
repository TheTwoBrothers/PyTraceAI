import os

import pytest

from app.dependencies import get_semantic_cache
from app.main import app

os.environ.pop("PYTRACEAI_API_KEY", None)


@pytest.fixture(autouse=True)
def no_real_models(monkeypatch):
    # API tests must not load the embedding model or touch local ChromaDB data.
    monkeypatch.delenv("PYTRACEAI_API_KEY", raising=False)
    app.dependency_overrides[get_semantic_cache] = lambda: None
    yield
    app.dependency_overrides.clear()
