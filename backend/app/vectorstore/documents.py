def build_error_document(report):
    error = report.get("error", {})

    if not isinstance(error, dict):
        error = {}

    frame = error.get("failing_frame")

    if not isinstance(frame, dict):
        frame = {}

    parts = [
        f"Error type: {error.get('error_type', '')}",
        f"Error message: {error.get('error_message', '')}",
        f"Function: {frame.get('function_name', '')}",
        f"Failing code: {frame.get('code_line', '')}"
    ]

    context = frame.get("code_context", [])

    if isinstance(context, list):
        code_lines = []

        for item in context[:10]:
            if isinstance(item, dict):
                code = item.get("code")

                if isinstance(code, str):
                    code_lines.append(code)

        if code_lines:
            parts.append(
                "Surrounding code:\n" + "\n".join(code_lines)
            )

    return "\n".join(parts)[:12000]