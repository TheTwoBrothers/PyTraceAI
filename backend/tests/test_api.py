import pytest
from app.dependencies import get_diagnosis_engine
from app.schemas.analysis import DiagnosisResult
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db
from app.models import ExceptionReport
from app.dependencies import get_semantic_cache
from app.models import DiagnosisCache


@pytest.fixture
def api_client(tmp_path):
    database_path = tmp_path / "test.db"

    test_engine = create_engine(
        f"sqlite:///{database_path.as_posix()}",
        connect_args={"check_same_thread": False}
    )

    TestSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False
    )

    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def sample_report():
    return {
        "execution_environment": "main_thread",
        "error": {
            "error_type": "ZeroDivisionError",
            "error_message": "division by zero",
            "stack_frames": [
                {
                    "file_name": "example.py",
                    "line_number": 5,
                    "function_name": "calculate",
                    "code_line": "result = a / b",
                    "code_context": [
                        {
                            "line_number": 5,
                            "code": "result = a / b",
                            "is_error_line": True
                        }
                    ]
                }
            ],
            "failing_frame": {
                "file_name": "example.py",
                "line_number": 5,
                "function_name": "calculate",
                "code_line": "result = a / b",
                "code_context": []
            },
            "full_traceback": "ZeroDivisionError: division by zero"
        }
    }


def test_health_endpoint(api_client):
    response = api_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_diagnose_accepts_and_saves_report(api_client):
    response = api_client.post(
        "/api/v1/diagnose",
        json=sample_report()
    )

    assert response.status_code == 202

    data = response.json()

    assert data["status"] == "accepted"
    assert data["request_id"]
    assert data["message"] == "Exception report saved successfully."


def test_diagnose_accepts_thread_metadata(api_client):
    report = sample_report()
    report["execution_environment"] = "thread"
    report["thread_name"] = "Worker-1"

    response = api_client.post(
        "/api/v1/diagnose",
        json=report
    )

    assert response.status_code == 202


def test_diagnose_rejects_invalid_report(api_client):
    response = api_client.post(
        "/api/v1/diagnose",
        json={
            "execution_environment": "main_thread"
        }
    )

    assert response.status_code == 422


def test_diagnose_rejects_invalid_environment(api_client):
    report = sample_report()
    report["execution_environment"] = "unknown"

    response = api_client.post(
        "/api/v1/diagnose",
        json=report
    )

    assert response.status_code == 422


def test_diagnose_rejects_oversized_body(api_client):
    response = api_client.post(
        "/api/v1/diagnose",
        content=b"x" * (1024 * 1024 + 1)
    )

    assert response.status_code == 413


def test_retrieve_saved_report(api_client):
    response = api_client.post(
        "/api/v1/diagnose",
        json=sample_report()
    )

    request_id = response.json()["request_id"]

    retrieved = api_client.get(
        f"/api/v1/reports/{request_id}"
    )

    assert retrieved.status_code == 200

    data = retrieved.json()

    assert data["request_id"] == request_id
    assert data["execution_environment"] == "main_thread"
    assert data["error_type"] == "ZeroDivisionError"
    assert data["error_message"] == "division by zero"
    assert data["report_data"]["error"]["error_type"] == "ZeroDivisionError"
    assert data["created_at"]


def test_retrieve_unknown_report_returns_404(api_client):
    response = api_client.get(
        "/api/v1/reports/nonexistent-request-id"
    )

    assert response.status_code == 404

class FakeDiagnosisEngine:

    async def diagnose(self, report):
        return DiagnosisResult(
            root_cause="The denominator is zero.",
            explanation="Division by zero caused the exception.",
            suggested_fix="Check the denominator before division.",
            code_example="if b != 0:\n    result = a / b",
            confidence="high",
            needs_more_context=False,
            limitations=[]
        )


def test_run_and_retrieve_diagnosis(api_client):
    report_response = api_client.post(
        "/api/v1/diagnose",
        json=sample_report()
    )

    request_id = report_response.json()["request_id"]

    app.dependency_overrides[
        get_diagnosis_engine
    ] = lambda: FakeDiagnosisEngine()

    response = api_client.post(
        f"/api/v1/reports/{request_id}/diagnose"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "completed"
    assert data["diagnosis"]["root_cause"] == (
        "The denominator is zero."
    )

    saved = api_client.get(
        f"/api/v1/reports/{request_id}/diagnosis"
    )

    assert saved.status_code == 200
    assert saved.json()["diagnosis"]["confidence"] == "high"


def test_run_diagnosis_for_unknown_report(api_client):
    app.dependency_overrides[
        get_diagnosis_engine
    ] = lambda: FakeDiagnosisEngine()

    response = api_client.post(
        "/api/v1/reports/unknown-request-id/diagnose"
    )

    assert response.status_code == 404

class CountingDiagnosisEngine:

    def __init__(self, confidence="high", needs_more_context=False):
        self.calls = 0
        self.confidence = confidence
        self.needs_more_context = needs_more_context

    async def diagnose(self, report):
        self.calls += 1

        return DiagnosisResult(
            root_cause="The denominator is zero.",
            explanation="Division by zero caused the exception.",
            suggested_fix="Check the denominator before division.",
            code_example="if b != 0:\n    result = a / b",
            confidence=self.confidence,
            needs_more_context=self.needs_more_context,
            limitations=[]
        )


def test_matching_report_uses_cached_diagnosis(api_client):
    engine = CountingDiagnosisEngine()

    app.dependency_overrides[
        get_diagnosis_engine
    ] = lambda: engine

    first_report = api_client.post(
        "/api/v1/diagnose",
        json=sample_report()
    )

    first_id = first_report.json()["request_id"]

    first_result = api_client.post(
        f"/api/v1/reports/{first_id}/diagnose"
    )

    assert first_result.status_code == 200
    assert first_result.json()["cache_hit"] is False

    second_report = api_client.post(
        "/api/v1/diagnose",
        json=sample_report()
    )

    second_id = second_report.json()["request_id"]

    second_result = api_client.post(
        f"/api/v1/reports/{second_id}/diagnose"
    )

    assert second_result.status_code == 200
    assert second_result.json()["cache_hit"] is True

    assert engine.calls == 1


def test_different_code_does_not_use_cached_diagnosis(api_client):
    engine = CountingDiagnosisEngine()

    app.dependency_overrides[
        get_diagnosis_engine
    ] = lambda: engine
    app.dependency_overrides[
    get_semantic_cache
] = lambda: None

    first_report = sample_report()

    second_report = sample_report()
    second_report["error"]["failing_frame"]["code_line"] = (
        "total = x / y"
    )

    for report_data in (first_report, second_report):
        response = api_client.post(
            "/api/v1/diagnose",
            json=report_data
        )

        request_id = response.json()["request_id"]

        result = api_client.post(
            f"/api/v1/reports/{request_id}/diagnose"
        )

        assert result.status_code == 200
        assert result.json()["cache_hit"] is False

    assert engine.calls == 2


def test_low_confidence_diagnosis_is_not_cached(api_client):
    engine = CountingDiagnosisEngine(
        confidence="low",
        needs_more_context=True
    )

    app.dependency_overrides[
        get_diagnosis_engine
    ] = lambda: engine

    for _ in range(2):
        response = api_client.post(
            "/api/v1/diagnose",
            json=sample_report()
        )

        request_id = response.json()["request_id"]

        result = api_client.post(
            f"/api/v1/reports/{request_id}/diagnose"
        )

        assert result.status_code == 200
        assert result.json()["cache_hit"] is False

    assert engine.calls == 2

class FakeSemanticCache:

    async def find_cached(self, report, db):
        return (
            db.query(DiagnosisCache)
            .first()
        )

    async def index_cached(self, report, entry):
        return True


def test_semantic_cache_reuses_similar_report(api_client):
    engine = CountingDiagnosisEngine()
    semantic_cache = FakeSemanticCache()

    app.dependency_overrides[
        get_diagnosis_engine
    ] = lambda: engine

    app.dependency_overrides[
        get_semantic_cache
    ] = lambda: semantic_cache

    first_report = sample_report()

    first_response = api_client.post(
        "/api/v1/diagnose",
        json=first_report
    )

    first_id = first_response.json()["request_id"]

    first_result = api_client.post(
        f"/api/v1/reports/{first_id}/diagnose"
    )

    assert first_result.status_code == 200
    assert first_result.json()["cache_hit"] is False
    assert first_result.json()["cache_source"] == "none"

    second_report = sample_report()

    second_report["error"]["error_message"] = (
        "division or modulo by zero"
    )

    second_report["error"]["failing_frame"]["code_line"] = (
        "total = numerator / denominator"
    )

    second_response = api_client.post(
        "/api/v1/diagnose",
        json=second_report
    )

    second_id = second_response.json()["request_id"]

    second_result = api_client.post(
        f"/api/v1/reports/{second_id}/diagnose"
    )

    assert second_result.status_code == 200
    assert second_result.json()["cache_hit"] is True
    assert second_result.json()["cache_source"] == "semantic"

    assert engine.calls == 1

def save_report(api_client):
    response = api_client.post("/api/v1/diagnose", json=sample_report())
    return response.json()["request_id"]


def test_sources_are_returned_and_cached(api_client):

    class SourcedEngine(CountingDiagnosisEngine):
        sources = [{"title": "Errors", "url": "https://x", "excerpt": "e"}]

    app.dependency_overrides[get_diagnosis_engine] = lambda: SourcedEngine()

    for expected in ("none", "exact"):
        request_id = save_report(api_client)
        data = api_client.post(
            f"/api/v1/reports/{request_id}/diagnose"
        ).json()

        assert data["cache_source"] == expected
        assert data["sources"] == SourcedEngine.sources

    saved = api_client.get(f"/api/v1/reports/{request_id}/diagnosis").json()
    assert saved["sources"] == SourcedEngine.sources


def test_api_key_is_enforced_when_configured(api_client, monkeypatch):
    monkeypatch.setenv("PYTRACEAI_API_KEY", "local-key")

    denied = api_client.post("/api/v1/diagnose", json=sample_report())
    allowed = api_client.post(
        "/api/v1/diagnose",
        json=sample_report(),
        headers={"X-API-Key": "local-key"}
    )

    assert denied.status_code == 401
    assert allowed.status_code == 202
    assert api_client.get("/health").status_code == 200
