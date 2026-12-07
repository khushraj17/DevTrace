
from pydantic import BaseModel, ConfigDict, Field


class ContextSource(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str
    file_path: str
    qualified_name: str
    start_line: int
    end_line: int
    score: float = Field(ge=-1.0, le=1.0)


class BuiltContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    context: str
    sources: list[ContextSource]
    total_chars: int

    @property
    def allowed_source_ids(self) -> list[str]:
        return [source.source_id for source in self.sources]
