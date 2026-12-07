
from pydantic import BaseModel, ConfigDict, Field


class RAGAnswer(BaseModel):
    """Structured answer generated from repository evidence."""

    model_config = ConfigDict(extra="forbid")

    answer: str = Field(
        description="Answer to the user's question using retrieved code evidence."
    )

    citations: list[str] = Field(
        description="Source IDs supporting the answer. Use only supplied source IDs."
    )

    insufficient_evidence: bool = Field(
        description="True when retrieved context does not sufficiently answer the question."
    )


class LLMUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class LLMResult(BaseModel):
    answer: RAGAnswer
    model: str
    usage: LLMUsage
