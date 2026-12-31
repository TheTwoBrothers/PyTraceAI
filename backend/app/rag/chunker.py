def chunk_text(text, max_chars=1400, overlap=200):
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")

    if overlap < 0 or overlap >= max_chars:
        raise ValueError("overlap must be between 0 and max_chars")

    text = text.strip()

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        hard_end = min(start + max_chars, len(text))
        end = hard_end

        if hard_end < len(text):
            lower_bound = start + max_chars // 2

            for separator in ("\n\n", "\n", ". ", " "):
                position = text.rfind(
                    separator,
                    lower_bound,
                    hard_end
                )

                if position != -1:
                    end = position + len(separator)
                    break

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - overlap

    return chunks