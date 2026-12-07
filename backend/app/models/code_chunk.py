
from uuid import UUID, uuid4
from datetime import datetime
from sqlalchemy import (
    String,
    Text,
    Integer,
    Boolean,
    DateTime,
    Uuid,
    ForeignKey,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector

from app.db.database import Base


class CodeChunk(Base):

    __tablename__ = "code_chunks"

    # Unique identifier
    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4
    )

    # Repository relationship
    repository_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("repositories.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Code element information
    file_path: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    element_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    qualified_name: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    parent_name: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    parent_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    class_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    # Source code location
    start_line: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    end_line: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    language: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    # Actual source code
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    # Contextual information
    parent_context: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    class_context: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    is_oversized: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    # Vector embedding
    embedding: Mapped[list[float]] = mapped_column(
        Vector(384),
        nullable=False
    )

    embedding_model: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    # Creation timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # Relationship back to repository
    repository = relationship(
        "Repository",
        back_populates="chunks"
    )

    def __repr__(self):
        return (
            f"CodeChunk("
            f"name={self.qualified_name!r}, "
            f"file={self.file_path!r})"
        )
