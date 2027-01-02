from typing import Literal
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class DiagnosisResult(BaseModel):

    model_config = ConfigDict(extra="forbid")

    root_cause: str = Field(
        min_length=1,
        max_length=3000
    )

    explanation: str = Field(
        min_length=1,
        max_length=5000
    )

    suggested_fix: str = Field(
        min_length=1,
        max_length=5000
    )

    code_example: str | None = Field(
        default=None,
        max_length=10000
    )

    confidence: Literal[
        "low",
        "medium",
        "high"
    ]

    needs_more_context: bool = False

    limitations: list[str] = Field(
        default_factory=list,
        max_length=10
    )
class DocumentationSource(BaseModel):

    title: str | None = None
    url: str
    excerpt: str = ""


class DiagnosisRunResponse(BaseModel):

    request_id: str

    status: Literal["completed"] = "completed"

    diagnosis: DiagnosisResult

    created_at: datetime

    cache_hit: bool = False

    cache_source: Literal["exact", "semantic", "none"] = "none"

    sources: list[DocumentationSource] = Field(default_factory=list)
