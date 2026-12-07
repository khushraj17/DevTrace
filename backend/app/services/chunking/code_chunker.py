
from dataclasses import dataclass
from pathlib import Path
from textwrap import indent
from uuid import uuid4

from app.services.parsing.code_parser import CodeElement


@dataclass
class CodeChunk:
    chunk_id: str
    repository_id: str
    file_path: str

    element_type: str
    name: str
    qualified_name: str

    parent_name: str | None
    parent_type: str | None
    class_name: str | None

    start_line: int
    end_line: int
    language: str

    content: str
    embedding_text: str

    parent_context: str | None = None
    class_context: str | None = None
    is_oversized: bool = False


class CodeChunker:

    def __init__(self, max_chars: int = 4000):
        self.max_chars = max_chars

    def build_embedding_text(
        self,
        element: CodeElement,
        content: str,
        language: str,
        class_context: str | None = None,
    ) -> str:

        parts = [
            f"Language: {language}",
            f"Element type: {element.element_type}",
            f"Name: {element.qualified_name}",
        ]

        if element.class_name:
            parts.append(f"Class: {element.class_name}")

        if element.parent_name:
            parts.append(f"Parent: {element.parent_name}")

        if element.parent_context:
            parts.append(
                f"Parent declaration:\n{element.parent_context}"
            )

        # Add class context to methods, not class-context chunks.
        if class_context and element.element_type != "class":
            parts.append(
                f"Class context:\n{class_context}"
            )

        parts.append(f"Code:\n{content}")

        return "\n\n".join(parts)

    def chunk_file(
        self,
        elements: list[CodeElement],
        file_path: str,
        language: str,
        repository_id: str,
    ) -> list[CodeChunk]:

        chunks = []

        for element in elements:

            # Imports will be stored separately as file metadata.
            if element.element_type == "import":
                continue

            # 1. Create class-context chunks.
            if element.element_type == "class":

                class_context = (
                    indent(element.class_context, "    ")
                    if element.class_context
                    else ""
                )

                content = "\n".join(
                    part
                    for part in [
                        element.declaration,
                        class_context,
                    ]
                    if part and part.strip()
                )

            # 2. Create function and nested-function chunks.
            else:
                content = element.source_code

            if not content or not content.strip():
                continue

            # 3. Prepare text for embedding generation.
            embedding_text = self.build_embedding_text(
                element=element,
                content=content,
                language=language,
                class_context=element.class_context,
            )

            # 4. Create the CodeChunk object.
            chunk = CodeChunk(
                chunk_id=str(uuid4()),
                repository_id=repository_id,
                file_path=str(Path(file_path).as_posix()),

                element_type=element.element_type,
                name=element.name,
                qualified_name=element.qualified_name,

                parent_name=element.parent_name,
                parent_type=element.parent_type,
                class_name=element.class_name,

                start_line=element.start_line,
                end_line=element.end_line,
                language=language,

                content=content,
                embedding_text=embedding_text,

                parent_context=element.parent_context,
                class_context=element.class_context,

                is_oversized=len(embedding_text) > self.max_chars,
            )

            chunks.append(chunk)

        return chunks
