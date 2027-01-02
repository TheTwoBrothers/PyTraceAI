import hashlib
from app.rag.config import RAG_COLLECTION

from app.rag.chunker import chunk_text
from app.rag.loader import fetch_documentation_pages
from app.vectorstore import (
    ChromaConfig,
    ChromaVectorStore,
    SentenceTransformerEmbedder
)



def create_record_id(url, chunk_index):
    value = f"{url}:{chunk_index}"

    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()


def ingest_documentation():
    print("Fetching official documentation...")

    pages, failures = fetch_documentation_pages()

    if not pages:
        raise RuntimeError(
            f"No documentation pages were loaded. Failures: {failures}"
        )

    print(f"Successfully fetched {len(pages)} pages.")

    print("Initializing RAG vector store...")

    store = ChromaVectorStore(
        ChromaConfig(
            collection_name=RAG_COLLECTION
        )
    )

    embedder = SentenceTransformerEmbedder()

    total_chunks = 0

    for page in pages:
        chunks = chunk_text(page.text)

        print(
            f"Processing: {page.title} "
            f"({len(chunks)} chunks)"
        )

        # Drop the old chunks so a shorter page leaves nothing stale.
        store.delete_source(page.url)

        official_python = page.url.startswith("https://docs.python.org/")

        for index, chunk in enumerate(chunks):
            document = (
                f"Documentation: {page.title}\n"
                f"Source: {page.url}\n\n"
                f"{chunk}"
            )

            embedding = embedder.encode(document)

            record_id = create_record_id(
                page.url,
                index
            )

            metadata = {
                "source_type": (
                    "official_python_docs" if official_python
                    else "official_library_docs"
                ),
                "source_url": page.url,
                "source_title": page.title,
                "chunk_index": index,
                "python_version": "3.13" if official_python else ""
            }

            store.upsert(
                record_id=record_id,
                embedding=embedding,
                document=document,
                metadata=metadata
            )

            total_chunks += 1

    print("\nDocumentation ingestion completed.")

    print(f"Pages processed: {len(pages)}")
    print(f"Chunks stored: {total_chunks}")
    print(f"ChromaDB collection: {RAG_COLLECTION}")

    if failures:
        print(f"\nFailed pages: {len(failures)}")

        for failure in failures:
            print(f"- {failure['url']}: {failure['error']}")

    return total_chunks


if __name__ == "__main__":
    ingest_documentation()
