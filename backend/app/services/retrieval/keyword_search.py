
import re
from dataclasses import dataclass
from uuid import UUID
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.models.code_chunk import CodeChunk


@dataclass
class KeywordSearchResult:
    chunk: CodeChunk
    score: float
    rank: int


class KeywordSearchService:

    MAX_TOP_K = 100

    STOP_WORDS = {
        "where", "is", "the", "a", "an", "in", "on",
        "how", "does", "do", "what", "which", "when",
        "defined", "implemented", "find", "show",
        "are", "was", "were", "and", "or", "to",
    }

    SYNONYMS = {
        "authentication": ["auth"],
        "authorization": ["auth"],
        "retry": ["401", "attempt", "calls"],
        "counter": ["count", "calls"],
        "redirects": ["redirect"],
        "reset": ["initialize"],
    }

    def _extract_terms(self, query: str) -> list[str]:
        query = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", query)
        query = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", query)

        terms = re.findall(r"[a-zA-Z0-9]+", query.lower())

        expanded = []

        for term in terms:
            if term in self.STOP_WORDS:
                continue

            expanded.append(term)

            synonyms = self.SYNONYMS.get(term, [])
            expanded.extend(synonyms)

        return list(dict.fromkeys(expanded))

    
    def search(
        self,
        db: Session,
        repository_id: UUID,
        query: str,
        top_k: int = 10,
    ) -> list[KeywordSearchResult]:

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if (
            not isinstance(top_k, int)
            or isinstance(top_k, bool)
            or not 1 <= top_k <= self.MAX_TOP_K
        ):
            raise ValueError("top_k must be between 1 and 100.")

        terms = self._extract_terms(query)

        if not terms:
            return []

        tsquery = func.to_tsquery(
            "simple",
            " | ".join(terms),
        )

        # Normalize symbol names for better identifier matching.
        symbol_text = func.concat_ws(
            " ",
            CodeChunk.name,
            CodeChunk.qualified_name,
        )

        symbol_text = func.regexp_replace(
            symbol_text,
            r"([A-Z]+)([A-Z][a-z])",
            r"\1 \2",
            "g",
        )

        symbol_text = func.regexp_replace(
            symbol_text,
            r"([a-z0-9])([A-Z])",
            r"\1 \2",
            "g",
        )

        symbol_text = func.regexp_replace(
            symbol_text,
            r"[^a-zA-Z0-9]+",
            " ",
            "g",
        )

        symbol_vector = func.to_tsvector(
            "simple",
            symbol_text,
        )

        content_vector = func.to_tsvector(
            "simple",
            func.concat_ws(
                " ",
                CodeChunk.file_path,
                CodeChunk.content,
            ),
        )

        # Detect fully qualified symbol queries.
        identifiers = re.findall(
            r"\b[A-Za-z_][A-Za-z0-9_]*"
            r"(?:\.[A-Za-z_][A-Za-z0-9_]*)+\b",
            query,
        )

        exact_conditions = [
            CodeChunk.qualified_name == identifier
            for identifier in identifiers
        ]

        exact_match = (
            or_(*exact_conditions)
            if exact_conditions
            else False
        )

        symbol_match = symbol_vector.op("@@")(tsquery)
        content_match = content_vector.op("@@")(tsquery)

        symbol_score = func.ts_rank_cd(
            symbol_vector,
            tsquery,
        )

        content_score = func.ts_rank_cd(
            content_vector,
            tsquery,
        )

        # Exact symbol match always outranks ordinary text matches.
        is_test_file = (
            CodeChunk.file_path.ilike("tests/%")
            | CodeChunk.file_path.ilike("%/tests/%")
            | CodeChunk.file_path.ilike("test_%")
            | CodeChunk.file_path.ilike("%/test_%")
        )

        implementation_boost = case(
            (is_test_file, -2.0),
            else_=1.0,
        )

        rank_score = case(
            (exact_match, 1000.0),
            else_=(
                symbol_score * 3.0
                + content_score
                + implementation_boost
            ),
        ).label("keyword_score")

        statement = (
            select(CodeChunk, rank_score)
            .where(CodeChunk.repository_id == repository_id)
            .where(
                or_(
                    exact_match,
                    symbol_match,
                    content_match,
                )
            )
            .order_by(
                rank_score.desc(),
                CodeChunk.qualified_name.asc(),
            )
            .limit(top_k)
        )

        rows = db.execute(statement).all()

        return [
            KeywordSearchResult(
                chunk=chunk,
                score=float(score),
                rank=index,
            )
            for index, (chunk, score) in enumerate(rows, start=1)
        ]
