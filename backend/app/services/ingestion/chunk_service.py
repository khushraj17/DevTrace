
from uuid import UUID

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models.code_chunk import CodeChunk as CodeChunkModel
from app.services.chunking.code_chunker import CodeChunk as ChunkData
from app.services.embeddings.embedding_service import EmbeddingService
from app.models.repository import Repository


def replace_repository_chunks(
    db: Session,
    repository_id: UUID,
    chunks: list[ChunkData],
    vectors,
) -> int:

    repository_uuid = (
        repository_id
        if isinstance(repository_id, UUID)
        else UUID(str(repository_id))
    )

    # 1. Validate chunk-vector count
    if len(chunks) != len(vectors):
        raise ValueError(
            "Number of chunks and embeddings does not match."
        )

    # 2. Prepare database records before deleting old records
    records = []

    for chunk, vector in zip(chunks, vectors):

        if len(vector) != 384:
            raise ValueError("Embedding dimension must be 384.")

        chunk_repository_id = (
            chunk.repository_id
            if isinstance(chunk.repository_id, UUID)
            else UUID(str(chunk.repository_id))
        )

        if chunk_repository_id != repository_uuid:
            raise ValueError("Chunk belongs to a different repository.")

        chunk_uuid = (
            chunk.chunk_id
            if isinstance(chunk.chunk_id, UUID)
            else UUID(str(chunk.chunk_id))
        )

        embedding_values = (
            vector.tolist()
            if hasattr(vector, "tolist")
            else list(vector)
        )

        record = CodeChunkModel(
            id=chunk_uuid,
            repository_id=repository_uuid,

            file_path=chunk.file_path,
            element_type=chunk.element_type,
            name=chunk.name,
            qualified_name=chunk.qualified_name,

            parent_name=chunk.parent_name,
            parent_type=chunk.parent_type,
            class_name=chunk.class_name,

            start_line=chunk.start_line,
            end_line=chunk.end_line,
            language=chunk.language,

            content=chunk.content,
            parent_context=chunk.parent_context,
            class_context=chunk.class_context,

            is_oversized=chunk.is_oversized,

            embedding=embedding_values,
            embedding_model=EmbeddingService.MODEL_NAME,
        )

        records.append(record)

    # 3. Replace old chunks inside one transaction
    try:
        repository = db.get(Repository, repository_uuid)

        if repository is None:
            raise ValueError("Repository record not found.")

        db.execute(
            delete(CodeChunkModel).where(
                CodeChunkModel.repository_id == repository_uuid
            )
        )

        db.add_all(records)

        repository.status = "completed"
        repository.error_message = None

        db.commit()

        return len(records)

    except Exception:
        db.rollback()
        raise
