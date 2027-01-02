import asyncio

from app.rag.config import (
    RAG_CANDIDATE_MULTIPLIER,
    RAG_COLLECTION,
    RAG_DEFAULT_TOP_K,
    RAG_MIN_CANDIDATES
)
from app.vectorstore import (
    ChromaConfig,
    ChromaVectorStore,
    SentenceTransformerEmbedder
)


class DocumentationRetriever:

    def __init__(self, store=None, embedder=None):
        self.store = store or ChromaVectorStore(
            ChromaConfig(collection_name=RAG_COLLECTION)
        )

        self.embedder = embedder or SentenceTransformerEmbedder()

    async def retrieve(self, query, top_k=RAG_DEFAULT_TOP_K):
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        if (
            isinstance(top_k, bool)
            or not isinstance(top_k, int)
            or top_k <= 0
        ):
            raise ValueError("top_k must be a positive integer.")

        embedding = await self.embedder.aencode(query.strip())

        # Several chunks of one page can rank together, so fetch extra
        # candidates and keep the closest chunk of each source.
        matches = await asyncio.to_thread(
            self.store.query_documents,
            embedding=embedding,
            n_results=max(
                RAG_MIN_CANDIDATES,
                top_k * RAG_CANDIDATE_MULTIPLIER
            )
        )

        results = []
        seen_sources = set()

        for match in matches:
            metadata = match.get("metadata") or {}
            source_url = metadata.get("source_url")

            if not source_url or source_url in seen_sources:
                continue

            seen_sources.add(source_url)

            results.append({
                "id": match.get("id"),
                "document": match.get("document", ""),
                "source_url": source_url,
                "source_title": metadata.get("source_title"),
                "chunk_index": metadata.get("chunk_index"),
                "python_version": metadata.get("python_version"),
                "distance": match.get("distance")
            })

            if len(results) == top_k:
                break

        return results
