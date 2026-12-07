
import re
from uuid import uuid4

from app.services.chunking.code_chunker import CodeChunk

class DocumentChunker:
    HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
    FENCE_PATTERN = re.compile(r"^\s*(```+|~~~+)")

    def __init__(self, max_chars: int = 4000):
        if max_chars <= 0:
            raise ValueError("max_chars must be positive")

        self.max_chars = max_chars

    def _extract_sections(self, source: str):
        """Return heading-aware sections with original line numbers."""
        lines = source.splitlines()
        sections = []
        heading_stack = []
        current_lines = []
        current_start = 1
        current_path = []
        in_fence = False
        fence_marker = None

        def flush():
            nonlocal current_lines, current_start

            if current_lines:
                content = "\n".join(current_lines).strip()
                if content:
                    sections.append({
                        "heading_path": list(current_path),
                        "content": content,
                        "start_line": current_start,
                        "end_line": current_start + len(current_lines) - 1,
                    })

            current_lines = []

        for line_number, line in enumerate(lines, start=1):
            fence_match = self.FENCE_PATTERN.match(line)

            if fence_match:
                marker = fence_match.group(1)

                if not in_fence:
                    in_fence = True
                    fence_marker = marker[0]
                elif marker[0] == fence_marker:
                    in_fence = False
                    fence_marker = None

                if not current_lines:
                    current_start = line_number

                current_lines.append(line)
                continue

            heading_match = None if in_fence else self.HEADING_PATTERN.match(line)

            if heading_match:
                flush()

                level = len(heading_match.group(1))
                heading = heading_match.group(2).strip()

                heading_stack = heading_stack[:level - 1]
                heading_stack.append(heading)
                current_path = list(heading_stack)

                current_start = line_number
                current_lines = [line]
                continue

            if not current_lines:
                current_start = line_number

            current_lines.append(line)

        flush()
        return sections

    def _split_oversized(self, content: str):
        """Split oversized content, preferring line boundaries."""
        lines = content.splitlines()
        parts = []
        current = []

        for line in lines:
            candidate = "\n".join(current + [line])

            if len(candidate) <= self.max_chars:
                current.append(line)
                continue

            if current:
                parts.append("\n".join(current))
                current = []

            # A single line can exceed max_chars.
            while len(line) > self.max_chars:
                parts.append(line[:self.max_chars])
                line = line[self.max_chars:]

            if line:
                current = [line]

        if current:
            parts.append("\n".join(current))

        return parts

    def chunk_file(
        self,
        source: str,
        file_path: str,
        language: str,
        repository_id: str,
    ):
        if not source or not source.strip():
            return []

        sections = self._extract_sections(source)
        chunks = []

        for section in sections:
            content = section["content"]
            heading_path = section["heading_path"]
            heading_context = " > ".join(heading_path) or "Document"

            if len(content) <= self.max_chars:
                parts = [content]
            else:
                parts = self._split_oversized(content)

            # Locate each part in the original section.
            search_from = 0

            for part_index, part in enumerate(parts, start=1):
                relative_position = content.find(part, search_from)

                if relative_position == -1:
                    relative_position = search_from

                start_line = (
                    section["start_line"]
                    + content[:relative_position].count("\n")
                )
                end_line = start_line + part.count("\n")

                search_from = relative_position + len(part)

                embedding_text = (
                    f"Document: {file_path}\n"
                    f"Section: {heading_context}\n"
                    f"Element: documentation\n"
                    f"Lines: {start_line}-{end_line}\n"
                    f"Content:\n{part}"
                )

                chunks.append(
                    CodeChunk(
                        chunk_id=uuid4(),
                        repository_id=repository_id,
                        file_path=file_path,
                        element_type="documentation",
                        name=f"section_{len(chunks) + 1:04d}",
                        qualified_name=f"{file_path}::{heading_context}",
                        parent_name=heading_path[-2] if len(heading_path) > 1 else None,
                        parent_type="heading" if len(heading_path) > 1 else None,
                        class_name=None,
                        start_line=start_line,
                        end_line=end_line,
                        language=language,
                        content=part,
                        embedding_text=embedding_text,
                        parent_context=heading_context,
                        class_context=None,
                        is_oversized=False,
                    )
                )

        return chunks