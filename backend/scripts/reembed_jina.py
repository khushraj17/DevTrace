
import logging
import shutil

from sqlalchemy import text

from app.db.database import SessionLocal
from app.models.repository import Repository
from app.services.ingestion.ingestion_service import IngestionService


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


def main():
    db = SessionLocal()
    service = IngestionService()

    try:
        # Only repositories that still have old embeddings.
        rows = db.execute(
            text("""
                SELECT DISTINCT repository_id
                FROM code_chunks
                WHERE embedding_old IS NOT NULL
            """)
        ).all()

        repository_ids = [row[0] for row in rows]

        logger.info(
            "Found %d repositories requiring re-embedding.",
            len(repository_ids),
        )

        successful = 0
        failed = 0
        skipped = 0

        for index, repository_id in enumerate(repository_ids, start=1):
            cloned = None

            repository = db.get(Repository, repository_id)

            if repository is None:
                logger.warning(
                    "Repository %s not found. Skipping.",
                    repository_id,
                )
                skipped += 1
                continue

            logger.info(
                "[%d/%d] Processing %s/%s",
                index,
                len(repository_ids),
                repository.owner,
                repository.name,
            )

            try:
                # Clone the GitHub repository.
                cloned = service.repository_loader.clone(repository.url)

                # Parse files and generate chunks.
                chunks = service.process_repository_files(
                    str(cloned.local_path),
                    str(repository.id),
                )

                if not chunks:
                    raise RuntimeError(
                        "No chunks generated. Existing data was not replaced."
                    )

                logger.info("Generated %d chunks.", len(chunks))

                # Generate 768-dimensional Jina embeddings.
                vectors = service.generate_embeddings(chunks)

                if len(vectors) != len(chunks):
                    raise RuntimeError(
                        "Chunk and embedding counts do not match."
                    )

                logger.info(
                    "Generated %d embeddings. Persisting...",
                    len(vectors),
                )

                # Replaces this repository's old chunks transactionally.
                service.persist_chunks(
                    db,
                    str(repository.id),
                    chunks,
                    vectors,
                )

                successful += 1

                logger.info(
                    "SUCCESS: %s/%s",
                    repository.owner,
                    repository.name,
                )

            except Exception:
                db.rollback()
                failed += 1

                logger.exception(
                    "FAILED: %s/%s. Existing chunks should remain intact.",
                    repository.owner,
                    repository.name,
                )

            finally:
                if cloned and cloned.local_path.exists():
                    shutil.rmtree(
                        cloned.local_path,
                        ignore_errors=True,
                    )

        logger.info("Migration finished.")
        logger.info("Successful: %d", successful)
        logger.info("Failed: %d", failed)
        logger.info("Skipped: %d", skipped)

    finally:
        db.close()


if __name__ == "__main__":
    main()
