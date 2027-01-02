import traceback
import linecache


MAX_FRAMES = 50


def get_code_context(filename, lineno, context_lines=2):
    lines = linecache.getlines(filename)

    if not lines:
        return []

    start = max(1, lineno - context_lines)
    end = min(len(lines), lineno + context_lines)

    context = []

    for line_number in range(start, end + 1):
        context.append({
            "line_number": line_number,
            "code": lines[line_number - 1].rstrip("\n"),
            "is_error_line": line_number == lineno
        })

    return context


def _safe_preview(value, max_chars, seen=None):
    if seen is None:
        seen = set()

    if type(value) is str:
        if len(value) > max_chars:
            return value[:max_chars] + "... [truncated]"
        return value

    if type(value) in (int, float, bool) or value is None:
        return value

    if type(value) is bytes:
        return f"<bytes: {len(value)} bytes>"

    if type(value) not in (dict, list, tuple, set):
        return f"<{type(value).__name__}>"

    object_id = id(value)

    if object_id in seen:
        return "<recursive reference>"

    seen.add(object_id)

    try:
        if type(value) is dict:
            result = {}

            for index, (key, item) in enumerate(value.items()):
                if index >= 5:
                    result["__omitted_items__"] = len(value) - 5
                    break

                safe_key = key if type(key) is str else "<non-string key>"

                result[safe_key] = _safe_preview(
                    item, max_chars, seen
                )

            return result

        items = []

        for index, item in enumerate(value):
            if index >= 5:
                items.append("... more items omitted")
                break

            items.append(_safe_preview(item, max_chars, seen))

        return items

    finally:
        seen.remove(object_id)


def _extract_local_variables(
    local_variables,
    max_variables=20,
    max_value_chars=500
):
    result = {}

    for index, (name, value) in enumerate(local_variables.items()):
        if index >= max_variables:
            result["__omitted_variables__"] = (
                len(local_variables) - max_variables
            )
            break

        result[name] = _safe_preview(value, max_value_chars)

    return result


def extract_error(
    exc_type,
    exc_value,
    exc_traceback,
    context_lines=2,
    include_locals=False,
    max_variables=20,
    max_value_chars=500
):
    frames = traceback.extract_tb(exc_traceback)
    stack_frames = []

    last_tb = exc_traceback

    while last_tb is not None and last_tb.tb_next is not None:
        last_tb = last_tb.tb_next

    # Keep the innermost frames; the backend accepts at most 100.
    frames = frames[-MAX_FRAMES:]

    for index, frame in enumerate(frames):
        frame_data = {
            "file_name": frame.filename,
            "line_number": frame.lineno,
            "function_name": frame.name,
            "code_line": frame.line,
            "code_context": get_code_context(
                frame.filename,
                frame.lineno,
                context_lines
            )
        }

        if include_locals and index == len(frames) - 1 and last_tb:
            frame_data["local_variables"] = _extract_local_variables(
                last_tb.tb_frame.f_locals,
                max_variables,
                max_value_chars
            )

        stack_frames.append(frame_data)

    full_traceback = "".join(
        traceback.format_exception(
            exc_type,
            exc_value,
            exc_traceback
        )
    )

    return {
        "error_type": exc_type.__name__,
        "error_message": str(exc_value),
        "stack_frames": stack_frames,
        "failing_frame": stack_frames[-1] if stack_frames else None,
        "full_traceback": full_traceback
    }
