
from __future__ import annotations
from datetime import datetime
from uuid import UUID, uuid4



from sqlalchemy import (
    String,
    Text,
    DateTime,
    Uuid,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Repository(Base):

    __tablename__ = "repositories"

    __table_args__ = (
        UniqueConstraint(
            "owner",
            "name",
            name="uq_repository_owner_name"
        ),
    )

    # Unique identifier for each indexed repository
    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4
    )

    # GitHub repository owner
    owner: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    # GitHub repository name
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    # Original GitHub URL
    url: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    # Commit that was indexed
    commit_sha: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True
    )

    # Record creation timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # One repository can have many code chunks
    chunks: Mapped[list["CodeChunk"]] = relationship(
        "CodeChunk",
        back_populates="repository",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="pending",
        server_default="pending"
        )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    def __repr__(self):
        return (
            f"Repository(owner={self.owner!r}, "
            f"name={self.name!r})"
        )
