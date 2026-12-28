from typing import Any, Literal
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class CodeContext(BaseModel):
    line_number: int = Field(ge=0)
    code: str = Field(max_length=10000)
    is_error_line: bool


class StackFrame(BaseModel):
    model_config = ConfigDict(extra="allow")

    file_name: str = Field(max_length=2048)
    line_number: int = Field(ge=0)
    function_name: str = Field(max_length=500)
    code_line: str | None = Field(default=None, max_length=10000)

    code_context: list[CodeContext] = Field(
        default_factory=list,
        max_length=200
    )

    local_variables: dict[str, Any] | None = None


class ErrorDetails(BaseModel):
    model_config = ConfigDict(extra="allow")

    error_type: str = Field(min_length=1, max_length=200)
    error_message: str = Field(max_length=65536)

    stack_frames: list[StackFrame] = Field(
        default_factory=list,
        max_length=100
    )

    failing_frame: StackFrame | None = None

    full_traceback: str = Field(
        default="",
        max_length=65536
    )


class DiagnosisRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    execution_environment: Literal[
        "main_thread",
        "thread",
        "asyncio",
        "ipython"
    ]

    error: ErrorDetails

    thread_name: str | None = Field(default=None, max_length=500)
    message: str | None = Field(default=None, max_length=10000)
    task_name: str | None = Field(default=None, max_length=500)

    cell_source: str | None = Field(default=None, max_length=50000)

    recent_cells: list[str] = Field(
        default_factory=list,
        max_length=50
    )


class DiagnosisResponse(BaseModel):
    status: Literal["accepted"] = "accepted"
    request_id: str
    message: str

class StoredReportResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    request_id: str
    execution_environment: str
    error_type: str
    error_message: str
    report_data: dict[str, Any]
    created_at: datetime