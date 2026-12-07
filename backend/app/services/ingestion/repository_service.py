from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.repository import Repository


def create_repository(
    db: Session,
    repository_id: UUID,
    owner: str,
    name: str,
    url: str,
    commit_sha: str,
) -> Repository:

    repository = Repository(
        id=repository_id,
        owner=owner,
        name=name,
        url=url,
        commit_sha=commit_sha,
    )

    try:
        db.add(repository)
        db.commit()
        db.refresh(repository)

        return repository

    except IntegrityError as exc:
        db.rollback()

        raise ValueError(
            f"Repository {owner}/{name} is already registered."
        ) from exc

    

def get_repository(
    db: Session,
    repository_id: UUID,
) -> Repository | None:

    statement = select(Repository).where(
        Repository.id == repository_id
    )

    return db.scalar(statement)


def list_repositories(
    db: Session,
) -> list[Repository]:

    statement = select(Repository).order_by(
        Repository.created_at.desc()
    )

    return list(db.scalars(statement).all())


def delete_repository(
    db: Session,
    repository_id: UUID,
) -> bool:

    repository = get_repository(db, repository_id)

    if repository is None:
        return False

    try:
        db.delete(repository)
        db.commit()
        return True

    except Exception:
        db.rollback()
        raise


def update_repository_status(
    db: Session,
    repository_id: UUID,
    status: str,
    error_message: str | None = None,
) -> Repository | None:

    repository = get_repository(db, repository_id)

    if repository is None:
        return None

    repository.status = status
    repository.error_message = error_message

    db.commit()
    db.refresh(repository)

    return repository


def get_repository_by_owner_name(
    db: Session,
    owner: str,
    name: str,
) -> Repository | None:

    statement = select(Repository).where(
        Repository.owner == owner,
        Repository.name == name,
    )

    return db.scalar(statement)