import pytest

from app.vectorstore import (
    ChromaConfig,
    ChromaVectorStore
)


def test_chroma_config_defaults():
    config = ChromaConfig()

    assert config.collection_name == "pytraceai_diagnoses"
    assert config.distance_threshold == 0.15
    assert config.n_results == 3
    assert config.persist_directory.name == "chroma-data-native"


def test_invalid_chroma_config():
    with pytest.raises(ValueError):
        ChromaConfig(distance_threshold=3)

    with pytest.raises(ValueError):
        ChromaConfig(n_results=0)


def test_native_chroma_upsert_and_query(tmp_path):
    config = ChromaConfig(
        persist_directory=tmp_path / "chroma",
        collection_name="test_diagnoses"
    )

    store = ChromaVectorStore(config)

    embedding = [1.0, 0.0, 0.0]

    store.upsert(
        record_id="record-1",
        embedding=embedding,
        document="ZeroDivisionError in calculate",
        metadata={
            "signature": "signature-1",
            "error_type": "ZeroDivisionError",
            "function_name": "calculate",
            "confidence": "high"
        }
    )

    results = store.query(
        embedding=embedding,
        error_type="ZeroDivisionError",
        function_name="calculate"
    )

    assert store.count() == 1
    assert len(results) == 1
    assert results[0]["id"] == "record-1"
    assert results[0]["distance"] < 0.001


def test_chroma_metadata_filter(tmp_path):
    store = ChromaVectorStore(
        ChromaConfig(
            persist_directory=tmp_path / "chroma",
            collection_name="test_filter"
        )
    )

    store.upsert(
        record_id="record-1",
        embedding=[1.0, 0.0, 0.0],
        document="Value error in parse",
        metadata={
            "signature": "signature-1",
            "error_type": "ValueError",
            "function_name": "parse",
            "confidence": "high"
        }
    )

    results = store.query(
        embedding=[1.0, 0.0, 0.0],
        error_type="ZeroDivisionError",
        function_name="parse"
    )

    assert results == []


def test_chroma_data_persists(tmp_path):
    path = tmp_path / "persistent_chroma"

    config = ChromaConfig(
        persist_directory=path,
        collection_name="test_persistence"
    )

    first_store = ChromaVectorStore(config)

    first_store.upsert(
        record_id="persistent-record",
        embedding=[1.0, 0.0, 0.0],
        document="Persistent diagnosis",
        metadata={
            "signature": "persistent-signature",
            "error_type": "ValueError",
            "function_name": "parse",
            "confidence": "high"
        }
    )

    assert first_store.count() == 1

    second_store = ChromaVectorStore(config)

    assert second_store.count() == 1