import json


def _serialized_size(payload):
    return len(
        json.dumps(
            payload,
            ensure_ascii=False,
            default=str
        ).encode("utf-8")
    )


def _truncate(value, max_chars, max_items):
    # Keep the end of strings and lists: tracebacks and stacks finish
    # with the failing line. No markers inside lists, so the schema holds.
    if isinstance(value, str):
        if len(value) <= max_chars:
            return value

        half = max_chars // 2
        return value[:half] + " ...[truncated]... " + value[-half:]

    if isinstance(value, dict):
        return {
            key: _truncate(item, max_chars, max_items)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            _truncate(item, max_chars, max_items)
            for item in value[-max_items:]
        ]

    return value


def limit_payload_size(payload, max_bytes):
    original_size = _serialized_size(payload)

    if original_size <= max_bytes:
        return payload

    for max_chars, max_items in ((2048, 20), (512, 5), (128, 1)):
        result = _truncate(payload, max_chars, max_items)
        result["_payload_truncated"] = True

        if _serialized_size(result) <= max_bytes:
            return result

    error = payload.get("error") or {}

    return {
        "execution_environment": payload.get("execution_environment"),
        "error": {
            "error_type": str(error.get("error_type", "Unknown"))[:100],
            "error_message": str(error.get("error_message", ""))[:100]
        },
        "_payload_truncated": True,
        "original_payload_size_bytes": original_size
    }
