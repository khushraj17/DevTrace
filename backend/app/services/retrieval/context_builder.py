
import re

from app.schemas.context import BuiltContext, ContextSource
from app.services.retrieval.vector_search import SearchResult
from app.services.retrieval.rank_fusion import FusedSearchResult

class ContextBuilder:

    def __init__(self, max_context_chars: int = 12000):
        if max_context_chars < 1:
            raise ValueError("Context limit must be positive.")

        self.max_context_chars = max_context_chars

    @staticmethod
    def _code_fence(content: str) -> str:
        """Choose a fence that does not occur inside the code."""

        backtick_runs = re.findall(r"`+", content)
        longest = max(
            (len(run) for run in backtick_runs),
            default=0,
        )

        return "`" * max(3, longest + 1)

    def build(
        self,
        results: list[SearchResult] | list[FusedSearchResult],
    ) -> BuiltContext:

        if not results:
            raise ValueError("No retrieval results provided.")

        blocks = []
        sources = []
        current_chars = 0

        for result in results:

            chunk = result.chunk

            if not chunk.content.strip():
                continue

            source_id = f"SRC-{len(sources) + 1}"

            fence = self._code_fence(chunk.content)

            block = (
                f"[{source_id}]\n"
                f"File: {chunk.file_path}\n"
                f"Symbol: {chunk.qualified_name}\n"
                f"Lines: {chunk.start_line}-{chunk.end_line}\n"
                f"Language: {chunk.language}\n"
                f"Relevance score: {result.score:.4f}\n"
                f"Code:\n"
                f"{fence}{chunk.language}\n"
                f"{chunk.content}\n"
                f"{fence}"
            )

            separator = "\n\n" if blocks else ""
            required_chars = len(separator) + len(block)

            # Never cut a code chunk in the middle.
            if current_chars + required_chars > self.max_context_chars:
                continue

            source = ContextSource(
                source_id=source_id,
                file_path=chunk.file_path,
                qualified_name=chunk.qualified_name,
                start_line=chunk.start_line,
                end_line=chunk.end_line,
                score=max(-1.0, min(1.0, float(result.score))),
            )

            blocks.append(block)
            sources.append(source)
            current_chars += required_chars

        if not sources:
            raise ValueError(
                "No retrieved chunks fit within the context limit."
            )

        return BuiltContext(
            context="\n\n".join(blocks),
            sources=sources,
            total_chars=current_chars,
        )
