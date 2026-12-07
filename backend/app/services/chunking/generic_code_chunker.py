
from uuid import uuid4

from app.services.chunking.code_chunker import CodeChunk


class GenericCodeChunker:
    """
    Fallback chunker for text-based files without
    an implemented structure-aware parser.
    """

    def __init__(
        self,
        max_chars: int = 4000,
        overlap_chars: int = 350,
    ):
        if max_chars <= 0:
            raise ValueError("max_chars must be positive.")

        if overlap_chars < 0 or overlap_chars >= max_chars:
            raise ValueError(
                "overlap_chars must be >= 0 and smaller than max_chars."
            )

        self.max_chars = max_chars
        self.overlap_chars = overlap_chars

    def chunk_file(
        self,
        source: str,
        file_path: str,
        language: str,
        repository_id: str,
    ) -> list[CodeChunk]:

        if not source or not source.strip():
            return []

        units = self._make_units(source)

        chunks = []
        start_index = 0
        chunk_number = 1

        while start_index < len(units):

            current_units = []
            current_size = 0
            end_index = start_index

            while end_index < len(units):
                unit_text, _, _ = units[end_index]

                if (
                    current_units
                    and current_size + len(unit_text) > self.max_chars
                ):
                    break

                current_units.append(units[end_index])
                current_size += len(unit_text)
                end_index += 1

                # A long line may have been split into smaller units.
                if current_size >= self.max_chars:
                    break

            content = "".join(
                unit[0] for unit in current_units
            )

            start_line = current_units[0][1]
            end_line = current_units[-1][2]

            name = f"chunk_{chunk_number:04d}"

            embedding_text = (
                f"Language: {language}\n"
                f"File: {file_path}\n"
                f"Element type: file_chunk\n"
                f"Chunk: {name}\n"
                f"Lines: {start_line}-{end_line}\n"
                f"Code:\n{content}"
            )

            chunks.append(
                CodeChunk(
                    chunk_id=str(uuid4()),
                    repository_id=repository_id,
                    file_path=file_path,
                    element_type="file_chunk",
                    name=name,
                    qualified_name=f"{file_path}::{name}",
                    parent_name=None,
                    parent_type=None,
                    class_name=None,
                    start_line=start_line,
                    end_line=end_line,
                    language=language,
                    content=content,
                    embedding_text=embedding_text,
                    parent_context=None,
                    class_context=None,
                    is_oversized=False,
                )
            )

            if end_index >= len(units):
                break

            # Move backwards enough to retain overlapping context.
            overlap_size = 0
            next_start = end_index

            while next_start > start_index + 1:
                previous_text = units[next_start - 1][0]

                if overlap_size + len(previous_text) > self.overlap_chars:
                    break

                overlap_size += len(previous_text)
                next_start -= 1

            # Guarantee forward progress.
            if next_start <= start_index:
                next_start = end_index

            start_index = next_start
            chunk_number += 1

        return chunks

    def _make_units(self, source: str):
        """
        Create line-based units. Extremely long lines are split
        into smaller fragments while preserving their line number.
        """

        units = []
        lines = source.splitlines(keepends=True)

        if not lines:
            return []

        for line_number, line in enumerate(lines, start=1):

            if len(line) <= self.max_chars:
                units.append(
                    (line, line_number, line_number)
                )
                continue

            # Handle a single line larger than max_chars.
            for offset in range(0, len(line), self.max_chars):
                fragment = line[offset:offset + self.max_chars]

                units.append(
                    (fragment, line_number, line_number)
                )

        return units
