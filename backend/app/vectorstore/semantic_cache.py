import asyncio
import logging

from datetime import datetime, timezone

from ..models import DiagnosisCache
from ..services.diagnosis_cache import build_cache_signature

from ..vectorstore import (
    ChromaConfig,
    ChromaVectorStore,
    SentenceTransformerEmbedder,
    build_error_document
)


logger = logging.getLogger(__name__)


class SemanticDiagnosisCache:

    def __init__(
        self,
        vector_store=None,
        embedder=None,
        config=None
    ):
        self.config = config or ChromaConfig()

        self.vector_store = (
            vector_store or ChromaVectorStore(self.config)
        )

        self.embedder = (
            embedder or SentenceTransformerEmbedder()
        )

    async def find_cached(self, report, db):
        signature = build_cache_signature(report)

        if signature is None:
            return None

        error = report["error"]
        frame = error["failing_frame"]

        error_type = error["error_type"]
        function_name = frame["function_name"]

        document = build_error_document(report)

        try:
            embedding = await self.embedder.aencode(document)

            matches = await asyncio.to_thread(
                self.vector_store.query,
                embedding,
                error_type,
                function_name,
                self.config.n_results
            )

            for match in matches:
                distance = match.get("distance")

                if (
                    not isinstance(distance, (int, float))
                    or distance > self.config.distance_threshold
                ):
                    continue

                metadata = match.get("metadata") or {}
                matched_signature = metadata.get("signature")

                if not matched_signature:
                    continue

                entry = (
                    db.query(DiagnosisCache)
                    .filter(
                        DiagnosisCache.signature == matched_signature
                    )
                    .first()
                )

                if entry is None or entry.error_type != error_type:
                    continue

                diagnosis = entry.diagnosis_data

                if (
                    diagnosis.get("confidence") != "high"
                    or diagnosis.get("needs_more_context", False)
                ):
                    continue

                entry.hit_count += 1
                entry.last_hit_at = datetime.now(timezone.utc)
                db.commit()

                return entry

        except Exception:
            logger.exception(
                "Semantic cache lookup failed; falling back to Gemini."
            )

        return None

    async def index_cached(self, report, entry):
        signature = build_cache_signature(report)

        if signature is None:
            return False

        diagnosis = entry.diagnosis_data

        if (
            diagnosis.get("confidence") != "high"
            or diagnosis.get("needs_more_context", False)
        ):
            return False

        error = report["error"]
        frame = error["failing_frame"]

        document = build_error_document(report)

        try:
            embedding = await self.embedder.aencode(document)

            metadata = {
                "signature": signature,
                "error_type": entry.error_type,
                "function_name": frame["function_name"],
                "confidence": diagnosis["confidence"]
            }

            await asyncio.to_thread(
                self.vector_store.upsert,
                signature,
                embedding,
                document,
                metadata
            )

            return True

        except Exception:
            logger.exception(
                "Could not index diagnosis in ChromaDB."
            )

            return False