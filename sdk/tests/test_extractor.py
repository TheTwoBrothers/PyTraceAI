from pytraceai.extraction import extract_error


def test_extract_error():

    try:
        10 / 0

    except ZeroDivisionError as exc:

        error_data = extract_error(
            type(exc),
            exc,
            exc.__traceback__
        )

    assert error_data["error_type"] == "ZeroDivisionError"

    assert error_data["error_message"] == "division by zero"

    assert len(error_data["stack_frames"]) > 0

    assert error_data["failing_frame"] is not None

    assert error_data["full_traceback"]