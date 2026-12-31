import pytest

from app.rag.chunker import chunk_text


def test_chunk_text_splits_large_document():
    text = "x" * 900

    chunks = chunk_text(
        text,
        max_chars=200,
        overlap=40
    )

    assert len(chunks) > 1
    assert all(len(chunk) <= 200 for chunk in chunks)


def test_chunk_text_preserves_overlap():
    text = "x" * 900

    chunks = chunk_text(
        text,
        max_chars=200,
        overlap=40
    )

    assert chunks[0][-40:] == chunks[1][:40]


def test_empty_text_returns_empty_list():
    assert chunk_text("") == []


def test_invalid_overlap_raises_error():
    with pytest.raises(ValueError):
        chunk_text("hello", max_chars=100, overlap=100)