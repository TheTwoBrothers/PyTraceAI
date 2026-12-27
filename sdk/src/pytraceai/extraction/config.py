from dataclasses import dataclass


@dataclass(frozen=True)
class CaptureConfig:

    context_lines: int = 2
    include_locals: bool = False
    max_variables: int = 20
    max_value_chars: int = 500
    max_payload_bytes: int = 65536
    max_recent_cells: int = 5
    include_notebook_cells: bool = True

    def __post_init__(self):
        if type(self.context_lines) is not int or not 0 <= self.context_lines <= 20:
            raise ValueError("context_lines must be between 0 and 20.")

        if type(self.include_locals) is not bool:
            raise ValueError("include_locals must be boolean.")

        if type(self.max_variables) is not int or not 1 <= self.max_variables <= 100:
            raise ValueError("max_variables must be between 1 and 100.")

        if type(self.max_value_chars) is not int or not 32 <= self.max_value_chars <= 5000:
            raise ValueError("max_value_chars must be between 32 and 5000.")

        if type(self.max_payload_bytes) is not int or not 1024 <= self.max_payload_bytes <= 10 * 1024 * 1024:
            raise ValueError("max_payload_bytes must be between 1024 and 10485760.")

        if type(self.max_recent_cells) is not int or not 1 <= self.max_recent_cells <= 50:
            raise ValueError("max_recent_cells must be between 1 and 50.")

        if type(self.include_notebook_cells) is not bool:
            raise ValueError("include_notebook_cells must be boolean.")