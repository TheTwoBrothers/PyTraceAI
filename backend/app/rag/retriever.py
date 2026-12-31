import asyncio

from app.rag.config import (
    RAG_COLLECTION,
    RAG_DEFAULT_TOP_K
)
from app.vectorstore import (
    ChromaConfig,
    ChromaVectorStore,
    SentenceTransformerEmbedder
)


class DocumentationRetriever:

    def __init__(self, store=None, embedder=None):
        self.store = store or ChromaVectorStore(
            ChromaConfig(
                collection_name=RAG_COLLECTION,
                n_results=RAG_DEFAULT_TOP_K
            )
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

        query = query.strip()

        embedding = await self.embedder.aencode(query)

        matches = await asyncio.to_thread(
            self.store.query_documents,
            embedding=embedding,
            n_results=top_k
        )

        results = []

        for match in matches:
            metadata = match.get("metadata") or {}

            results.append({
                "id": match.get("id"),
                "document": match.get("document", ""),
                "source_url": metadata.get("source_url"),
                "source_title": metadata.get("source_title"),
                "chunk_index": metadata.get("chunk_index"),
                "python_version": metadata.get("python_version"),
                "distance": match.get("distance")
            })

        return results