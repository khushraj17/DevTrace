from datetime import datetime
from pydantic import BaseModel, HttpUrl, ConfigDict


class RepositoryIngestRequest(BaseModel):
    github_url: HttpUrl


class RepositoryIngestResponse(BaseModel):
    repository_id: str
    owner: str
    name: str
    commit_sha: str
    status: str
    chunks_saved: int


class RepositoryResponse(BaseModel):
    id: str
    owner: str
    name: str
    url: str
    commit_sha: str | None
    status: str
    error_message: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
    already_indexed: bool = False