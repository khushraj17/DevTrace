import shutil

from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session

from app.services.ingestion.chunk_service import (
    replace_repository_chunks,
)
from app.services.ingestion.scanner import RepositoryScanner
from app.services.parsing.parsers.source_code_parser import SourceCodeParser
from app.services.chunking.code_chunker import CodeChunker

from app.services.chunking.generic_code_chunker import (
    GenericCodeChunker,
)

from sqlalchemy.orm import Session

from app.services.ingestion.repository_loader import RepositoryLoader
from app.services.ingestion.repository_service import (
    create_repository,
    update_repository_status,
    get_repository_by_owner_name,
)


import numpy as np

from app.services.embeddings.embedding_service import EmbeddingService

from app.models.repository import Repository as RepositoryModel
import logging

from app.services.chunking.generic_code_chunker import (
    GenericCodeChunker,
)

from app.services.chunking.document_chunker import DocumentChunker

from app.services.chunking.structured_file_chunker import (
    StructuredFileChunker,
)
from app.services.chunking.config_file_chunker import ConfigFileChunker
from app.services.embeddings.dependencies import get_embedding_service




class IngestionService:

    def __init__(self, embedding_service=None):
        self.repository_loader = RepositoryLoader()
        self.scanner = RepositoryScanner()
        self.parser = SourceCodeParser()
        self.chunker = CodeChunker()
        self.embedding_service = (
            embedding_service or get_embedding_service()
        )
        self.generic_chunker = GenericCodeChunker(
                max_chars=4000,
                overlap_chars=350,
            )
        self.document_chunker = DocumentChunker(max_chars=4000)
        self.structured_chunker = StructuredFileChunker(max_chars=4000)
        self.config_chunker = ConfigFileChunker(max_chars=4000)

       

    def register_repository(
        self,
        db: Session,
        github_url: str,
    ):

        # Step 1: Clone the GitHub repository
        cloned_repository = self.repository_loader.clone(
            github_url
        )

        # Step 2: Convert string UUID to Python UUID
        repository_id = UUID(
            cloned_repository.repository_id
        )

        # Step 3: Save repository metadata in PostgreSQL
        repository = create_repository(
            db=db,
            repository_id=repository_id,
            owner=cloned_repository.owner,
            name=cloned_repository.name,
            url=cloned_repository.url,
            commit_sha=cloned_repository.commit_sha,
        )

        # Step 4: Mark ingestion as processing
        update_repository_status(
            db=db,
            repository_id=repository_id,
            status="processing",
        )

        return {
            "repository_id": str(repository.id),
            "owner": repository.owner,
            "name": repository.name,
            "commit_sha": repository.commit_sha,
            "local_path": str(cloned_repository.local_path),
            "status": "processing",
        }

    
    
    
    def process_repository_files(self, repository_path: str, repository_id: str):
        import logging

        logger = logging.getLogger(__name__)

        file_records = self.scanner.scan(repository_path)
        all_chunks = []

        for file_record in file_records:
            source = self.scanner.read_file(repository_path, file_record)

            if not source or not source.strip():
                continue

            extension = file_record.extension.lower()
            chunks = []

            skip_generic_fallback = False

            # 1. Documentation files
            if extension in {".md", ".mdx"}:
                chunks = self.document_chunker.chunk_file(
                    source=source,
                    file_path=file_record.relative_path,
                    language=file_record.language,
                    repository_id=repository_id,
                )

            # 2. Structured files
            # Structured files: JSON, YAML, TOML
            if extension in {".json", ".yaml", ".yml", ".toml"}:

                try:
                    chunks = self.structured_chunker.chunk_file(
                        source=source,
                        file_path=file_record.relative_path,
                        language=file_record.language,
                        repository_id=repository_id,
                    )

                    all_chunks.extend(chunks)

                except ValueError as exc:
                    logger.warning(
                        "Skipping invalid structured file %s: %s",
                        file_record.relative_path,
                        exc,
                    )

                continue

            # 3. Configuration files
            # Configuration files
            elif (
                extension in {".ini", ".cfg", ".xml"}
                or file_record.language == "dotenv"
            ):
                try:
                    chunks = self.config_chunker.chunk_file(
                        source=source,
                        file_path=file_record.relative_path,
                        language=file_record.language,
                        repository_id=repository_id,
                    )

                except ValueError:
                    logger.exception(
                        "Configuration parsing failed for %s. Skipping file.",
                        file_record.relative_path,
                    )
                    skip_generic_fallback = True


            # 2. Source code files: AST parsing
            else:
                try:
                    elements = self.parser.parse_source(
                        source=source,
                        extension=extension,
                    )

                    if elements:
                        chunks = self.chunker.chunk_file(
                            elements=elements,
                            file_path=file_record.relative_path,
                            language=file_record.language,
                            repository_id=repository_id,
                        )

                except Exception:
                    logger.exception(
                        "AST parsing failed for %s",
                        file_record.relative_path,
                    )

            # 3. Generic fallback
            if not chunks and not skip_generic_fallback:
                logger.info(
                    "Using generic chunking for %s",
                    file_record.relative_path,
                )

                chunks = self.generic_chunker.chunk_file(
                    source=source,
                    file_path=file_record.relative_path,
                    language=file_record.language,
                    repository_id=repository_id,
                )

            all_chunks.extend(chunks)

        return all_chunks



    def generate_embeddings(self, chunks):

        if not chunks:
            return []

        # Step 1: Extract embedding text
        texts = [
            chunk.embedding_text
            for chunk in chunks
        ]

        # Step 2: Generate vectors
        vectors = self.embedding_service.embed_documents(texts)

        # Step 3: Validate vector shape
        expected_shape = (
                len(chunks),
                self.embedding_service.DIMENSION
            )

        if vectors.shape != expected_shape:
            raise ValueError(
                f"Invalid embedding shape: {vectors.shape}. "
                f"Expected: {expected_shape}"
            )

        # Step 4: Validate numerical values
        if not np.isfinite(vectors).all():
            raise ValueError(
                "Embeddings contain NaN or infinite values."
            )

        # Step 5: Validate zero vectors
        norms = np.linalg.norm(vectors, axis=1)

        if np.any(norms == 0):
            raise ValueError("Zero embeddings detected.")

        return vectors

    def persist_chunks(
        self,
        db,
        repository_id: str,
        chunks,
        vectors,
    ):

        count = replace_repository_chunks(
            db=db,
            repository_id=UUID(repository_id),
            chunks=chunks,
            vectors=vectors,
        )

        return {
            "repository_id": repository_id,
            "chunks_saved": count,
        }


    
    def ingest_repository(
        self,
        db: Session,
        github_url: str,
    ):
        cloned_repository = None
        repository_id = None
        processing_started = False

        try:
            # 1. Validate URL and extract repository identity.
            owner, name = self.repository_loader.validate_url(
                github_url
            )

            # 2. Check database BEFORE cloning.
            repository = get_repository_by_owner_name(
                db=db,
                owner=owner,
                name=name,
            )

            if repository is not None:

                # Already indexed: reuse existing analysis.
                if repository.status == "completed":
                    return {
                        "repository_id": str(repository.id),
                        "owner": repository.owner,
                        "name": repository.name,
                        "commit_sha": repository.commit_sha,
                        "status": "completed",
                        "chunks_saved": 0,
                        "already_indexed": True,
                    }

                # Another request is processing this repository.
                if repository.status == "processing":
                    return {
                        "repository_id": str(repository.id),
                        "owner": repository.owner,
                        "name": repository.name,
                        "commit_sha": repository.commit_sha,
                        "status": "processing",
                        "chunks_saved": 0,
                        "already_indexed": False,
                    }

            # 3. Clone only new or failed repositories.
            cloned_repository = self.repository_loader.clone(
                github_url
            )

            if repository is None:
                # First-time ingestion.
                repository_id = UUID(
                    cloned_repository.repository_id
                )

                repository = create_repository(
                    db=db,
                    repository_id=repository_id,
                    owner=cloned_repository.owner,
                    name=cloned_repository.name,
                    url=cloned_repository.url,
                    commit_sha=cloned_repository.commit_sha,
                )

            else:
                # Retry a previously failed repository.
                repository_id = repository.id

                repository.commit_sha = cloned_repository.commit_sha
                repository.url = cloned_repository.url

                db.commit()
                db.refresh(repository)

            # 4. Mark processing.
            update_repository_status(
                db=db,
                repository_id=repository_id,
                status="processing",
                error_message=None,
            )

            processing_started = True

            # 5. Scan, parse and generate chunks.
            chunks = self.process_repository_files(
                repository_path=str(cloned_repository.local_path),
                repository_id=str(repository_id),
            )

            # 6. Generate embeddings.
            vectors = self.generate_embeddings(chunks)

            # 7. Persist chunks.
            result = self.persist_chunks(
                db=db,
                repository_id=str(repository_id),
                chunks=chunks,
                vectors=vectors,
            )

            return {
                "repository_id": str(repository_id),
                "owner": repository.owner,
                "name": repository.name,
                "commit_sha": repository.commit_sha,
                "status": "completed",
                "chunks_saved": result["chunks_saved"],
                "already_indexed": False,
            }

        except Exception as exc:
            import logging

            logger = logging.getLogger(__name__)

            logger.exception(
                "Ingestion failed for repository_id=%s",
                repository_id,
            )

            if processing_started and repository_id is not None:
                try:
                    update_repository_status(
                        db=db,
                        repository_id=repository_id,
                        status="failed",
                        error_message=str(exc)[:2000],
                    )
                except Exception:
                    logger.exception(
                        "Failed to update repository status"
                    )
                    db.rollback()

            if (
                cloned_repository is not None
                and repository_id is not None
                and db.get(RepositoryModel, repository_id) is None
            ):
                shutil.rmtree(
                    cloned_repository.local_path,
                    ignore_errors=True,
                )

            raise

    
