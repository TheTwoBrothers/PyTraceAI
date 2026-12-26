import traceback
import linecache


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


def extract_error(exc_type, exc_value, exc_traceback):

    frames = traceback.extract_tb(exc_traceback)

    stack_frames = []

    for frame in frames:

        stack_frames.append({
            "file_name": frame.filename,
            "line_number": frame.lineno,
            "function_name": frame.name,
            "code_line": frame.line,
            "code_context": get_code_context(
                frame.filename,
                frame.lineno
            )
        })

    full_traceback = "".join(
        traceback.format_exception(
            exc_type,
            exc_value,
            exc_traceback
        )
    )

    error_data = {
        "error_type": exc_type.__name__,
        "error_message": str(exc_value),
        "stack_frames": stack_frames,
        "failing_frame": stack_frames[-1] if stack_frames else None,
        "full_traceback": full_traceback
    }

    return error_data