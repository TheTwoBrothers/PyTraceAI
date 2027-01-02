import chromadb

from .config import ChromaConfig


class ChromaClientError(Exception):
    pass


class ChromaVectorStore:

    def __init__(self, config=None, client=None):
        self.config = config or ChromaConfig()

        try:
            self.config.persist_directory.mkdir(
                parents=True,
                exist_ok=True
            )

            self.client = client or chromadb.PersistentClient(
                path=str(self.config.persist_directory)
            )

            self.collection = self.client.get_or_create_collection(
                name=self.config.collection_name,
                metadata={"hnsw:space": "cosine"},
                embedding_function=None
            )

        except Exception as exc:
            raise ChromaClientError(
                "Could not initialize ChromaDB."
            ) from exc

    def upsert(
        self,
        record_id,
        embedding,
        document,
        metadata
    ):
        try:
            self.collection.upsert(
                ids=[record_id],
                embeddings=[embedding],
                documents=[document],
                metadatas=[metadata]
            )

        except Exception as exc:
            raise ChromaClientError(
                "Could not store embedding in ChromaDB."
            ) from exc

    def query(
        self,
        embedding,
        error_type,
        function_name,
        n_results=None
    ):
        return self._query(embedding, n_results, {
            "$and": [
                {"error_type": {"$eq": error_type}},
                {"function_name": {"$eq": function_name}}
            ]
        })

    def query_documents(self, embedding, n_results=None):
        return self._query(embedding, n_results)

    def _query(self, embedding, n_results, where=None):
        try:
            result = self.collection.query(
                query_embeddings=[embedding],
                n_results=n_results or self.config.n_results,
                where=where,
                include=["metadatas", "documents", "distances"]
            )

            ids = (result.get("ids") or [[]])[0]

            return [
                {
                    "id": record_id,
                    "distance": result["distances"][0][index],
                    "metadata": result["metadatas"][0][index],
                    "document": result["documents"][0][index]
                }
                for index, record_id in enumerate(ids)
            ]

        except Exception as exc:
            raise ChromaClientError(
                "Could not query ChromaDB."
            ) from exc

    def delete_source(self, source_url):
        self.collection.delete(where={"source_url": source_url})

    def count(self):
        return self.collection.count()
