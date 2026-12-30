import asyncio
import threading


class SentenceTransformerEmbedder:

    def __init__(
        self,
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        device="cpu",
        model=None
    ):
        self.model_name = model_name
        self.device = device
        self._model = model
        self._lock = threading.Lock()

    def _get_model(self):
        if self._model is not None:
            return self._model

        with self._lock:
            if self._model is None:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(
                    self.model_name,
                    device=self.device
                )

        return self._model

    def encode(self, text):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Embedding text cannot be empty.")

        vector = self._get_model().encode(
    text,
    normalize_embeddings=True
)

        if hasattr(vector, "tolist"):
            vector = vector.tolist()

        return [float(value) for value in vector]

    async def aencode(self, text):
        return await asyncio.to_thread(
            self.encode,
            text
        )