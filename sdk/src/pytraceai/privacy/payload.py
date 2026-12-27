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
    if isinstance(value, str):
        if len(value) > max_chars:
            return value[:max_chars] + "... [truncated]"
        return value

    if isinstance(value, dict):
        result = {}

        for index, (key, item) in enumerate(value.items()):
            if index >= max_items:
                result["_omitted_fields"] = len(value) - max_items
                break

            result[key] = _truncate(item, max_chars, max_items)

        return result

    if isinstance(value, list):
        result = [
            _truncate(item, max_chars, max_items)
            for item in value[:max_items]
        ]

        if len(value) > max_items:
            result.append({
                "_omitted_items": len(value) - max_items
            })

        return result

    if isinstance(value, tuple):
        return tuple(
            _truncate(item, max_chars, max_items)
            for item in value[:max_items]
        )

    return value


def limit_payload_size(payload, max_bytes):
    original_size = _serialized_size(payload)

    if original_size <= max_bytes:
        return payload

    limits = [
        (2048, 50),
        (1024, 25),
        (512, 12),
        (256, 6),
        (128, 3),
        (64, 1),
        (32, 0)
    ]

    for max_chars, max_items in limits:
        result = _truncate(payload, max_chars, max_items)

        if isinstance(result, dict):
            result["_payload_truncated"] = True

        if _serialized_size(result) <= max_bytes:
            return result

    return {
        "_payload_truncated": True,
        "message": "Report exceeded the configured payload limit.",
        "original_payload_size_bytes": original_size
    }