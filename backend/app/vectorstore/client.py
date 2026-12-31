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
        try:
            result = self.collection.query(
                query_embeddings=[embedding],
                n_results=n_results or self.config.n_results,
                where={
    "$and": [
        {"error_type": {"$eq": error_type}},
        {"function_name": {"$eq": function_name}}
    ]
},
                include=[
                    "metadatas",
                    "documents",
                    "distances"
                ]
            )

            ids = result.get("ids") or [[]]
            distances = result.get("distances") or [[]]
            metadatas = result.get("metadatas") or [[]]
            documents = result.get("documents") or [[]]

            matches = []

            for index, record_id in enumerate(ids[0]):
                matches.append({
                    "id": record_id,
                    "distance": distances[0][index],
                    "metadata": metadatas[0][index],
                    "document": documents[0][index]
                })

            return matches

        except Exception as exc:
            raise ChromaClientError(
                "Could not query ChromaDB."
            ) from exc
    def query_documents(self, embedding, n_results=None):
        try:
            result = self.collection.query(
                query_embeddings=[embedding],
                n_results=n_results or self.config.n_results,
                include=[
                    "metadatas",
                    "documents",
                    "distances"
                ]
            )

            ids = result.get("ids") or [[]]
            distances = result.get("distances") or [[]]
            metadatas = result.get("metadatas") or [[]]
            documents = result.get("documents") or [[]]

            matches = []

            for index, record_id in enumerate(ids[0]):
                matches.append({
                    "id": record_id,
                    "distance": distances[0][index],
                    "metadata": metadatas[0][index],
                    "document": documents[0][index]
                })

            return matches

        except Exception as exc:
            raise ChromaClientError(
                "Could not query documentation from ChromaDB."
            ) from exc    

    def count(self):
        return self.collection.count()