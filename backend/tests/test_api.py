from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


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


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_diagnose_accepts_valid_report():
    response = client.post(
        "/api/v1/diagnose",
        json=sample_report()
    )

    assert response.status_code == 202

    data = response.json()

    assert data["status"] == "accepted"
    assert data["request_id"]
    assert "received" in data["message"]


def test_diagnose_accepts_thread_metadata():
    report = sample_report()
    report["execution_environment"] = "thread"
    report["thread_name"] = "Worker-1"

    response = client.post(
        "/api/v1/diagnose",
        json=report
    )

    assert response.status_code == 202


def test_diagnose_rejects_invalid_report():
    response = client.post(
        "/api/v1/diagnose",
        json={
            "execution_environment": "main_thread"
        }
    )

    assert response.status_code == 422


def test_diagnose_rejects_invalid_environment():
    report = sample_report()
    report["execution_environment"] = "unknown"

    response = client.post(
        "/api/v1/diagnose",
        json=report
    )

    assert response.status_code == 422


def test_diagnose_rejects_oversized_body():
    response = client.post(
        "/api/v1/diagnose",
        content=b"x" * (1024 * 1024 + 1)
    )

    assert response.status_code == 413