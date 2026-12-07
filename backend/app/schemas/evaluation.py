
from pydantic import BaseModel, ConfigDict, Field


class RetrievalTestCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1)

    # Known relevant symbols, established by manually inspecting the repository.
    relevant_symbols: list[str] = Field(min_length=1)

    repository_id: str


class RetrievalMetricResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str
    precision_at_k: float
    recall_at_k: float
    reciprocal_rank: float
    retrieved_symbols: list[str]
    relevant_symbols: list[str]


class EvaluationSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    k: int
    total_questions: int
    mean_precision_at_k: float
    mean_recall_at_k: float
    mean_reciprocal_rank: float
    results: list[RetrievalMetricResult]
