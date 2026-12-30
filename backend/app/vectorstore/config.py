from dataclasses import dataclass, field
from pathlib import Path
from math import isfinite


@dataclass(frozen=True)
class ChromaConfig:

    persist_directory: Path = field(
        default_factory=lambda: (
            Path(__file__).resolve().parents[2]
            / "chroma-data-native"
        )
    )

    collection_name: str = "pytraceai_diagnoses"
    distance_threshold: float = 0.15
    n_results: int = 3

    def __post_init__(self):
        if not 3 <= len(self.collection_name) <= 63:
            raise ValueError("Invalid collection name length.")

        if (
            isinstance(self.distance_threshold, bool)
            or not isinstance(self.distance_threshold, (int, float))
            or not isfinite(self.distance_threshold)
            or not 0 < self.distance_threshold <= 2
        ):
            raise ValueError("Invalid distance threshold.")

        if type(self.n_results) is not int or not 1 <= self.n_results <= 20:
            raise ValueError("n_results must be between 1 and 20.")

        object.__setattr__(
            self,
            "persist_directory",
            Path(self.persist_directory)
        )