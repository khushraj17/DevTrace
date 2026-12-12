import re
from dataclasses import replace

from app.services.retrieval.rank_fusion import FusedSearchResult


class SymbolAwareReranker:

    STOP_WORDS = {
        "where", "is", "the", "a", "an", "to", "of", "in",
        "on", "does", "do", "how", "what", "which", "and",
        "for", "with", "when", "this", "that",
    }

    CALLABLE_INTENT_PATTERNS = [
        r"\bapplied\s+to\b",
        r"\bapply\s+to\b",
        r"\bused\s+on\b",
        r"\bcalled\s+on\b",
        r"\battached\s+to\b",
        r"\bapplied\s+when\b",
    ]

    def _tokens(self, text: str) -> set[str]:
        # Split camelCase and PascalCase identifiers.
        text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
        text = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", text)

        tokens = set(re.findall(r"[a-zA-Z0-9]+", text.lower()))
        return tokens - self.STOP_WORDS

    def _has_callable_intent(self, query: str) -> bool:
        return any(
            re.search(pattern, query.lower())
            for pattern in self.CALLABLE_INTENT_PATTERNS
        )

    def _calculate_score(
        self,
        query: str,
        result: FusedSearchResult,
    ) -> tuple[float, list[str]]:

        chunk = result.chunk

        # Always use the original RRF score as the baseline.
        base_score = (
            result.fusion_score
            if result.fusion_score is not None
            else result.score
        )

        score = base_score
        reasons = []

        query_tokens = self._tokens(query)

        class_name = getattr(chunk, "class_name", None) or ""
        qualified_name = getattr(chunk, "qualified_name", "") or ""

        # Signal 1: Does the candidate belong to the class
        # discussed in the question?
        class_tokens = self._tokens(class_name)

        if query_tokens and class_tokens:
            overlap = query_tokens & class_tokens

            if overlap:
                score += 0.006 * (
                    len(overlap) / len(class_tokens)
                )
                reasons.append("class_name_match")

        # Signal 2: The question describes applying something
        # to a request. A matching class's __call__ method is
        # a strong candidate for that behavior.
        is_callable = qualified_name.split(".")[-1] == "__call__"

        if (
            is_callable
            and class_tokens
            and query_tokens.intersection(class_tokens)
            and self._has_callable_intent(query)
        ):
            score += 0.012
            reasons.append("callable_intent_match")

        # Signal 3: Avoid promoting tests over implementation.
        file_path = (chunk.file_path or "").replace("\\", "/").lower()

        is_test_file = (
            file_path.startswith("tests/")
            or "/tests/" in file_path
            or file_path.startswith("test_")
            or "/test_" in file_path
        )

        if is_test_file:
            score -= 0.004
            reasons.append("test_file_penalty")

        # Signal 4: Nested helpers are less likely to be the
        # main answer than their enclosing method.
        if qualified_name.count(".") >= 2:
            score -= 0.002
            reasons.append("nested_helper_penalty")

        return score, reasons

    def rerank(
        self,
        query: str,
        results: list[FusedSearchResult],
        top_k: int = 5,
    ) -> list[FusedSearchResult]:

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if (
            not isinstance(top_k, int)
            or isinstance(top_k, bool)
            or not 1 <= top_k <= 100
        ):
            raise ValueError("top_k must be between 1 and 100.")
        reranked = []

        for result in results:
            score, reasons = self._calculate_score(query, result)

            reranked.append(
                replace(
                    result,
                    score=score,
                    fusion_score=(
                        result.fusion_score
                        if result.fusion_score is not None
                        else result.score
                    ),
                    rerank_reasons=reasons,
                )
            )

        reranked.sort(
            key=lambda result: result.score,
            reverse=True,
        )

        return reranked[:top_k]