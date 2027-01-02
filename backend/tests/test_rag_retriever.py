import asyncio

import pytest

from app.rag.retriever import DocumentationRetriever
from app.vectorstore import ChromaConfig, ChromaVectorStore


class FakeEmbedder:

    async def aencode(self, text):
        return [1.0, 0.0, 0.0]


class FakeStore:

    def __init__(self):
        self.embedding = None
        self.n_results = None

    def query_documents(self, embedding, n_results=None):
        self.embedding = embedding
        self.n_results = n_results

        return [{
            "id": "doc-1",
            "document": "Python raises ZeroDivisionError when dividing by zero.",
            "distance": 0.12,
            "metadata": {
                "source_url": "https://docs.python.org/3.13/library/exceptions.html",
                "source_title": "Built-in Exceptions",
                "chunk_index": 2,
                "python_version": "3.13"
            }
        }]


def test_retriever_returns_documents_and_metadata():
    store = FakeStore()

    retriever = DocumentationRetriever(
        store=store,
        embedder=FakeEmbedder()
    )

    results = asyncio.run(
        retriever.retrieve(
            "Why does division by zero raise an exception?",
            top_k=3
        )
    )

    assert len(results) == 1
    assert results[0]["source_title"] == "Built-in Exceptions"
    assert results[0]["source_url"].startswith("https://docs.python.org/")
    assert results[0]["distance"] == 0.12
    assert store.n_results == 60


def test_retriever_returns_distinct_sources():

    class RepeatedStore:

        def query_documents(self, embedding, n_results=None):
            assert n_results == 50

            return [
                {
                    "id": str(index),
                    "document": "text",
                    "distance": index / 10,
                    "metadata": {"source_url": url}
                }
                for index, url in enumerate("aaabacd")
            ]

    retriever = DocumentationRetriever(
        store=RepeatedStore(),
        embedder=FakeEmbedder()
    )

    results = asyncio.run(retriever.retrieve("error", top_k=2))

    assert [item["source_url"] for item in results] == ["a", "b"]
    assert [item["distance"] for item in results] == [0.0, 0.3]


def test_delete_source_removes_only_that_page(tmp_path):
    store = ChromaVectorStore(
        ChromaConfig(
            persist_directory=tmp_path / "chroma",
            collection_name="rag_delete_test"
        )
    )

    for name in ("a", "b"):
        store.upsert(name, [1.0, 0.0, 0.0], name, {"source_url": name})

    store.delete_source("a")

    assert store.count() == 1


def test_retriever_rejects_empty_query():
    retriever = DocumentationRetriever(
        store=FakeStore(),
        embedder=FakeEmbedder()
    )

    with pytest.raises(ValueError):
        asyncio.run(retriever.retrieve("   "))


@pytest.mark.parametrize("top_k", [0, -1, 1.5, True])
def test_retriever_rejects_invalid_top_k(top_k):
    retriever = DocumentationRetriever(
        store=FakeStore(),
        embedder=FakeEmbedder()
    )

    with pytest.raises(ValueError):
        asyncio.run(
            retriever.retrieve("Python exception", top_k=top_k)
        )


def test_chroma_document_query_without_metadata_filters(tmp_path):
    store = ChromaVectorStore(
        ChromaConfig(
            persist_directory=tmp_path / "chroma",
            collection_name="rag_retrieval_test"
        )
    )

    store.upsert(
        record_id="rag-doc-1",
        embedding=[1.0, 0.0, 0.0],
        document="Python ZeroDivisionError documentation.",
        metadata={
            "source_title": "Built-in Exceptions",
            "source_url": "https://docs.python.org/3.13/library/exceptions.html",
            "chunk_index": 0
        }
    )

    results = store.query_documents(
        embedding=[1.0, 0.0, 0.0],
        n_results=3
    )

    assert len(results) == 1
    assert results[0]["id"] == "rag-doc-1"
    assert results[0]["metadata"]["source_title"] == "Built-in Exceptions"
