import asyncio

import pytest

from app.vectorstore import (
    SentenceTransformerEmbedder,
    build_error_document
)


class FakeEmbeddingModel:

    def encode(self, text, normalize_embeddings=False):
        assert normalize_embeddings is True

        return [0.1, 0.2, 0.3]


def test_embedding_generation():
    embedder = SentenceTransformerEmbedder(
        model=FakeEmbeddingModel()
    )

    vector = embedder.encode("Python division error")

    assert vector == [0.1, 0.2, 0.3]


def test_async_embedding_generation():
    embedder = SentenceTransformerEmbedder(
        model=FakeEmbeddingModel()
    )

    vector = asyncio.run(
        embedder.aencode("Python runtime exception")
    )

    assert len(vector) == 3


def test_empty_embedding_text_rejected():
    embedder = SentenceTransformerEmbedder(
        model=FakeEmbeddingModel()
    )

    with pytest.raises(ValueError):
        embedder.encode("")


def test_error_document_contains_relevant_context():
    report = {
        "error": {
            "error_type": "ZeroDivisionError",
            "error_message": "division by zero",
            "failing_frame": {
                "function_name": "calculate",
                "code_line": "result = a / b",
                "code_context": [
                    {
                        "code": "a = 10"
                    },
                    {
                        "code": "b = 0"
                    },
                    {
                        "code": "result = a / b"
                    }
                ],
                "local_variables": {
                    "password": "should-not-be-embedded"
                }
            }
        }
    }

    document = build_error_document(report)

    assert "ZeroDivisionError" in document
    assert "calculate" in document
    assert "result = a / b" in document
    assert "should-not-be-embedded" not in document
      