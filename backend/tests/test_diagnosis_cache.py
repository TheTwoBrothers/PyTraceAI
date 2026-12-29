from app.services.diagnosis_cache import build_cache_signature


def sample_report():
    return {
        "execution_environment": "main_thread",
        "error": {
            "error_type": "ZeroDivisionError",
            "error_message": "division by zero",
            "failing_frame": {
                "function_name": "calculate",
                "code_line": "result = a / b",
                "code_context": [
                    {
                        "code": "result = a / b"
                    }
                ]
            }
        }
    }


def test_same_report_generates_same_signature():
    report = sample_report()

    first = build_cache_signature(report)
    second = build_cache_signature(report)

    assert first == second
    assert len(first) == 64


def test_different_code_generates_different_signature():
    first_report = sample_report()
    second_report = sample_report()

    second_report["error"]["failing_frame"]["code_line"] = (
        "total = x / y"
    )

    first = build_cache_signature(first_report)
    second = build_cache_signature(second_report)

    assert first != second


def test_report_without_failing_frame_is_not_cached():
    report = {
        "error": {
            "error_type": "ValueError",
            "error_message": "invalid value",
            "failing_frame": None
        }
    }

    assert build_cache_signature(report) is None