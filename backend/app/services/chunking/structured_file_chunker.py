
import json
import re
from uuid import uuid4
import tomllib
import yaml

from app.services.chunking.code_chunker import CodeChunk


class StructuredFileChunker:
    def __init__(self, max_chars: int = 4000):
        if max_chars <= 0:
            raise ValueError("max_chars must be positive")

        self.max_chars = max_chars

    def _serialize(self, value):
        return json.dumps(
            value,
            ensure_ascii=False,
            indent=2,
        )

    def _child_path(self, parent_path: str, key):
        if isinstance(key, int):
            return f"{parent_path}[{key}]"

        if re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", str(key)):
            return f"{parent_path}.{key}"

        return f"{parent_path}[{json.dumps(str(key))}]"

    def _split_string(self, value: str):
        """Split an exceptionally large string without losing characters."""
        return [
            value[i:i + self.max_chars]
            for i in range(0, len(value), self.max_chars)
        ]

    def _build_chunks(self, value, path="$"):
        serialized = self._serialize(value)

        # Keep the complete logical value when it fits.
        if len(serialized) <= self.max_chars:
            return [(path, serialized)]

        # Recursively split oversized objects.
        if isinstance(value, dict):
            chunks = []

            for key, child_value in value.items():
                child_path = self._child_path(path, key)
                chunks.extend(
                    self._build_chunks(child_value, child_path)
                )

            return chunks

        # Recursively split oversized arrays.
        if isinstance(value, list):
            chunks = []

            for index, child_value in enumerate(value):
                child_path = self._child_path(path, index)
                chunks.extend(
                    self._build_chunks(child_value, child_path)
                )

            return chunks

        # A single oversized string cannot be split further structurally.
        if isinstance(value, str):
            fragments = self._split_string(value)

            return [
                (f"{path} [fragment {index + 1}/{len(fragments)}]", fragment)
                for index, fragment in enumerate(fragments)
            ]

        # Other scalar values should normally fit.
        raise ValueError(
            f"Unable to split structured value at {path}"
        )

    def _parse_source(self, source: str, language: str):
        try:
            if language == "json":
                return json.loads(source)

            if language == "yaml":
                return yaml.safe_load(source)

            if language == "toml":
                return tomllib.loads(source)

            raise ValueError(f"Unsupported structured format: {language}")

        except (json.JSONDecodeError, yaml.YAMLError, tomllib.TOMLDecodeError) as exc:
            raise ValueError(
                f"Invalid {language.upper()} content: {exc}"
            ) from exc

    def chunk_file(
        self,
        source: str,
        file_path: str,
        language: str,
        repository_id: str,
    ):
        if not source or not source.strip():
            return []

        try:
            data = self._parse_source(source, language.lower())
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Invalid JSON in {file_path}: {exc}"
            ) from exc

        structured_chunks = self._build_chunks(data, "$")
        total_lines = len(source.splitlines()) or 1

        chunks = []

        for index, (path, content) in enumerate(
            structured_chunks,
            start=1,
        ):
            embedding_text = (
                f"File: {file_path}\n"
                f"Language: {language}\n"
                f"Element: structured_data\n"
                f"JSON Path: {path}\n"
                f"Content:\n{content}"
            )

            chunks.append(
                CodeChunk(
                    chunk_id=uuid4(),
                    repository_id=repository_id,
                    file_path=file_path,
                    element_type="structured_data",
                    name=path.split(".")[-1],
                    qualified_name=f"{file_path}::{path}",
                    parent_name=path.rsplit(".", 1)[0]
                    if "." in path else None,
                    parent_type="json_object",
                    class_name=None,
                    start_line=1,
                    end_line=total_lines,
                    language=language,
                    content=content,
                    embedding_text=embedding_text,
                    parent_context=path,
                    class_context=None,
                    is_oversized=False,
                )
            )

        return chunks
