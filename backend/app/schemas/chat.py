from pydantic import BaseModel, Field, field_validator, ConfigDict

from app.schemas.context import ContextSource
from app.schemas.llm import LLMUsage


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=10000)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message cannot be empty or whitespace.")
        return value


class ChatResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer: str
    citations: list[ContextSource]
    insufficient_evidence: bool
    model: str | None = None
    usage: LLMUsage | None = None