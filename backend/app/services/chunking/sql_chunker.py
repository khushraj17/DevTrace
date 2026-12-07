import re

from uuid import uuid4

from app.services.chunking.code_chunker import CodeChunk


class SQLChunker:
    """
    Statement-aware SQL chunker.

    Supports common SQL object types and preserves source locations.
    Does not perform full SQL dialect parsing.
    """

    OBJECT_PATTERNS = [
        (
            "table",
            re.compile(
                r"^\s*CREATE\s+(?:TEMPORARY\s+|TEMP\s+)?"
                r"(?:UNLOGGED\s+)?TABLE\s+"
                r"(?:IF\s+NOT\s+EXISTS\s+)?"
                r"([^\s(;]+)",
                re.IGNORECASE,
            ),
        ),
        (
            "view",
            re.compile(
                r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?"
                r"(?:MATERIALIZED\s+)?VIEW\s+"
                r"(?:IF\s+NOT\s+EXISTS\s+)?"
                r"([^\s(;]+)",
                re.IGNORECASE,
            ),
        ),
        (
            "index",
            re.compile(
                r"^\s*CREATE\s+(?:UNIQUE\s+)?INDEX\s+"
                r"(?:IF\s+NOT\s+EXISTS\s+)?"
                r"([^\s(;]+)",
                re.IGNORECASE,
            ),
        ),
        (
            "function",
            re.compile(
                r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?"
                r"FUNCTION\s+([^\s(]+)",
                re.IGNORECASE,
            ),
        ),
        (
            "procedure",
            re.compile(
                r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?"
                r"PROCEDURE\s+([^\s(]+)",
                re.IGNORECASE,
            ),
        ),
        (
            "alteration",
            re.compile(
                r"^\s*ALTER\s+TABLE\s+"
                r"([^\s(;]+)",
                re.IGNORECASE,
            ),
        ),
        (
            "query",
            re.compile(
                r"^\s*(INSERT|UPDATE|DELETE|SELECT|"
                r"WITH|TRUNCATE)\b",
                re.IGNORECASE,
            ),
        ),
    ]

    def __init__(self, max_chars: int = 4000):

        if max_chars <= 0:
            raise ValueError("max_chars must be positive.")

        self.max_chars = max_chars

    # --------------------------------------------------
    # PUBLIC API
    # --------------------------------------------------

    def chunk_file(
        self,
        source: str,
        file_path: str,
        language: str,
        repository_id: str,
    ) -> list[CodeChunk]:

        if not source or not source.strip():
            return []

        statements = self._split_statements(source)

        chunks = []

        for index, statement in enumerate(statements, start=1):

            content = statement["content"]

            object_type, object_name = self._identify_object(
                content,
                index,
            )

            context = f"{object_type}: {object_name}"

            fragments = self._split_oversized(
                content=content,
                start_line=statement["start_line"],
                end_line=statement["end_line"],
            )

            for fragment_index, fragment in enumerate(
                fragments,
                start=1,
            ):

                if len(fragments) == 1:
                    name = object_name
                else:
                    name = f"{object_name}_part_{fragment_index}"

                chunks.append(
                    self._create_chunk(
                        content=fragment["content"],
                        name=name,
                        object_type=object_type,
                        context=context,
                        file_path=file_path,
                        language=language,
                        repository_id=repository_id,
                        start_line=fragment["start_line"],
                        end_line=fragment["end_line"],
                    )
                )

        database_metadata = ""

        if object_type == "table":
            metadata = self._extract_table_metadata(content)
            database_metadata = self._format_table_metadata(metadata)


        return chunks

    # --------------------------------------------------
    # STATEMENT SCANNER
    # --------------------------------------------------

    def _split_statements(self, source: str):

        statements = []

        start = 0
        start_line = 1
        line_number = 1

        quote = None
        dollar_tag = None

        in_line_comment = False
        in_block_comment = False

        i = 0
        length = len(source)

        while i < length:

            char = source[i]
            next_char = source[i + 1] if i + 1 < length else ""

            if char == "\n":
                line_number += 1
                in_line_comment = False
                i += 1
                continue

            if in_line_comment:
                i += 1
                continue

            if in_block_comment:

                if char == "*" and next_char == "/":
                    in_block_comment = False
                    i += 2
                else:
                    i += 1

                continue

            if dollar_tag:

                if source.startswith(dollar_tag, i):
                    i += len(dollar_tag)
                    dollar_tag = None
                else:
                    i += 1

                continue

            if quote:

                if char == "\\" and quote in {"'", '"'}:
                    i += 2
                    continue

                if char == quote:

                    # SQL escaped quote: '' or "".
                    if next_char == quote:
                        i += 2
                        continue

                    quote = None

                i += 1
                continue

            # Line comments.
            if char == "-" and next_char == "-":
                in_line_comment = True
                i += 2
                continue

            # Block comments.
            if char == "/" and next_char == "*":
                in_block_comment = True
                i += 2
                continue

            # Quoted strings and identifiers.
            if char in {"'", '"', "`"}:
                quote = char
                i += 1
                continue

            # PostgreSQL dollar-quoted strings.
            if char == "$":

                match = re.match(
                    r"\$[A-Za-z_][A-Za-z0-9_]*\$|\$\$",
                    source[i:],
                )

                if match:
                    dollar_tag = match.group(0)
                    i += len(dollar_tag)
                    continue

            # Statement terminator.
            if char == ";":

                self._append_statement(
                    statements,
                    source,
                    start,
                    i + 1,
                    start_line,
                    line_number,
                )

                start = i + 1
                start_line = line_number

            i += 1

        # Handle trailing statement without semicolon.
        self._append_statement(
            statements,
            source,
            start,
            length,
            start_line,
            line_number,
        )

        return statements

    def _append_statement(
        self,
        statements,
        source,
        start,
        end,
        start_line,
        end_line,
    ):
        raw_content = source[start:end]

        if not raw_content.strip():
            return

        cursor = 0
        length = len(raw_content)

        # Remove leading whitespace and SQL comments.
        while cursor < length:

            # Whitespace
            if raw_content[cursor].isspace():
                cursor += 1
                continue

            # Single-line comment
            if raw_content.startswith("--", cursor):
                newline = raw_content.find("\n", cursor)

                if newline == -1:
                    cursor = length
                    break

                cursor = newline + 1
                continue

            # Block comment
            if raw_content.startswith("/*", cursor):
                comment_end = raw_content.find("*/", cursor + 2)

                if comment_end == -1:
                    raise ValueError("Unterminated SQL block comment.")

                cursor = comment_end + 2
                continue

            break

        content = raw_content[cursor:].strip()

        if not content:
            return

        actual_start = (
            start_line
            + raw_content[:cursor].count("\n")
        )

        actual_end = (
            actual_start
            + len(content.splitlines())
            - 1
        )

        statements.append({
            "content": content,
            "start_line": actual_start,
            "end_line": actual_end,
        })


    # --------------------------------------------------
    # OBJECT IDENTIFICATION
    # --------------------------------------------------

    def _identify_object(self, content: str, index: int):

        for object_type, pattern in self.OBJECT_PATTERNS:

            match = pattern.search(content)

            if match:

                object_name = match.group(1)

                if object_type == "query":
                    object_name = f"{object_name.lower()}_{index}"

                return object_type, object_name

        return "statement", f"statement_{index:04d}"

    # --------------------------------------------------
    # OVERSIZED STATEMENTS
    # --------------------------------------------------

    def _split_oversized(
        self,
        content: str,
        start_line: int,
        end_line: int,
    ):

        if len(content) <= self.max_chars:

            return [{
                "content": content,
                "start_line": start_line,
                "end_line": end_line,
            }]

        lines = content.splitlines(keepends=True)

        fragments = []

        current_lines = []
        current_size = 0
        current_start = start_line
        current_line = start_line

        for line in lines:

            if len(line) > self.max_chars:

                if current_lines:
                    fragments.append({
                        "content": "".join(current_lines),
                        "start_line": current_start,
                        "end_line": current_line - 1,
                    })

                    current_lines = []
                    current_size = 0

                for offset in range(
                    0,
                    len(line),
                    self.max_chars,
                ):

                    fragments.append({
                        "content": line[
                            offset:offset + self.max_chars
                        ],
                        "start_line": current_line,
                        "end_line": current_line,
                    })

                current_line += 1
                current_start = current_line
                continue

            if (
                current_lines
                and current_size + len(line) > self.max_chars
            ):

                fragments.append({
                    "content": "".join(current_lines),
                    "start_line": current_start,
                    "end_line": current_line - 1,
                })

                current_lines = []
                current_size = 0
                current_start = current_line

            current_lines.append(line)
            current_size += len(line)
            current_line += 1

        if current_lines:

            fragments.append({
                "content": "".join(current_lines),
                "start_line": current_start,
                "end_line": current_line - 1,
            })

        return fragments

    # --------------------------------------------------
    # CODE CHUNK CREATION
    # --------------------------------------------------

    def _create_chunk(
        self,
        content: str,
        name: str,
        object_type: str,
        context: str,
        file_path: str,
        language: str,
        repository_id: str,
        start_line: int,
        end_line: int,
    ) -> CodeChunk:

        embedding_text = (
            f"Language: {language}\n"
            f"File: {file_path}\n"
            f"Element type: {object_type}\n"
            f"Database object: {context}\n"
            f"Lines: {start_line}-{end_line}\n"
            f"SQL:\n{content}"
        )

        return CodeChunk(
            chunk_id=str(uuid4()),
            repository_id=repository_id,
            file_path=file_path,
            element_type=object_type,
            name=name,
            qualified_name=f"{file_path}::{name}",
            parent_name=context,
            parent_type="sql_object",
            class_name=None,
            start_line=start_line,
            end_line=end_line,
            language=language,
            content=content,
            embedding_text=embedding_text,
            parent_context=context,
            class_context=None,
            is_oversized=False,
            
        )


    def _extract_table_metadata(self, content: str) -> dict:
        """Extract primary-key and foreign-key information."""

        primary_keys = []
        foreign_keys = []

        identifier = r'(?:"[^"]+"|`[^`]+`|\[[^\]]+\]|[A-Za-z_][\w$]*)'

        # Table-level primary keys.
        pk_pattern = re.compile(
            rf"(?:CONSTRAINT\s+{identifier}\s+)?"
            rf"PRIMARY\s+KEY\s*\(([^)]+)\)",
            re.IGNORECASE,
        )

        for match in pk_pattern.finditer(content):
            primary_keys.extend(self._split_identifiers(match.group(1)))

        # Table-level foreign keys.
        fk_pattern = re.compile(
            rf"(?:CONSTRAINT\s+{identifier}\s+)?"
            rf"FOREIGN\s+KEY\s*\(([^)]+)\)\s*"
            rf"REFERENCES\s+({identifier}(?:\.{identifier})*)"
            rf"\s*\(([^)]+)\)",
            re.IGNORECASE,
        )

        for match in fk_pattern.finditer(content):
            foreign_keys.append({
                "columns": self._split_identifiers(match.group(1)),
                "referenced_table": match.group(2),
                "referenced_columns": self._split_identifiers(
                    match.group(3)
                ),
            })

        # Inline column-level constraints.
        for line in content.splitlines():

            column_match = re.match(
                rf"^\s*({identifier})\s+(.+)",
                line,
                re.IGNORECASE,
            )

            if not column_match:
                continue

            column = self._clean_identifier(column_match.group(1))
            definition = column_match.group(2)

            if column.upper() in {
                "CONSTRAINT", "PRIMARY", "FOREIGN",
                "UNIQUE", "CHECK",
            }:
                continue

            if re.search(r"\bPRIMARY\s+KEY\b", definition, re.IGNORECASE):
                primary_keys.append(column)

            inline_fk = re.search(
                rf"\bREFERENCES\s+"
                rf"({identifier}(?:\.{identifier})*)"
                rf"\s*\(([^)]+)\)",
                definition,
                re.IGNORECASE,
            )

            if inline_fk:
                foreign_keys.append({
                    "columns": [column],
                    "referenced_table": inline_fk.group(1),
                    "referenced_columns": self._split_identifiers(
                        inline_fk.group(2)
                    ),
                })

        # Remove duplicate primary keys.
        primary_keys = list(dict.fromkeys(primary_keys))

        # Remove duplicate foreign keys.
        unique_foreign_keys = []
        seen = set()

        for fk in foreign_keys:
            key = (
                tuple(fk["columns"]),
                fk["referenced_table"],
                tuple(fk["referenced_columns"]),
            )

            if key not in seen:
                seen.add(key)
                unique_foreign_keys.append(fk)

        return {
            "primary_keys": primary_keys,
            "foreign_keys": unique_foreign_keys,
        }


def _split_identifiers(self, value: str) -> list[str]:
    return [
        self._clean_identifier(item.strip())
        for item in value.split(",")
        if item.strip()
    ]


def _clean_identifier(self, identifier: str) -> str:
    identifier = identifier.strip()

    if (
        (identifier.startswith('"') and identifier.endswith('"'))
        or (identifier.startswith("`") and identifier.endswith("`"))
        or (identifier.startswith("[") and identifier.endswith("]"))
    ):
        return identifier[1:-1]

    return identifier


def _format_table_metadata(self, metadata: dict) -> str:
    lines = []

    if metadata["primary_keys"]:
        lines.append(
            "Primary keys: " +
            ", ".join(metadata["primary_keys"])
        )

    for fk in metadata["foreign_keys"]:
        source = ", ".join(fk["columns"])
        target = ", ".join(fk["referenced_columns"])

        lines.append(
            f"Foreign key: {source} -> "
            f"{fk['referenced_table']}.{target}"
        )

    return "\n".join(lines)