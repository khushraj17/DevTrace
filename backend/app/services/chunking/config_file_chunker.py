import configparser
import re

from dataclasses import dataclass, field
from io import StringIO
from uuid import uuid4
from xml.parsers import expat

from app.services.chunking.code_chunker import CodeChunk


@dataclass
class XMLNode:
    tag: str
    start_line: int
    end_line: int = 0
    children: list = field(default_factory=list)


class ConfigFileChunker:
    """
    Structure-aware chunker for configuration files.

    Supported:
    - INI / CFG
    - dotenv
    - XML

    Every chunk retains its original source line range.
    """

    SECRET_PATTERN = re.compile(
        r"(password|passwd|secret|token|api[_-]?key|"
        r"access[_-]?key|private[_-]?key|client[_-]?secret)",
        re.IGNORECASE,
    )

    SECTION_PATTERN = re.compile(r"^\s*\[([^\]]+)\]\s*$")

    KEY_PATTERN = re.compile(
        r"^\s*([^#;][^=:]*?)\s*[=:]"
    )

    def __init__(self, max_chars: int = 4000):

        if max_chars <= 0:
            raise ValueError("max_chars must be positive.")

        self.max_chars = max_chars

    def chunk_file(
        self,
        source: str,
        file_path: str,
        language: str,
        repository_id: str,
    ) -> list[CodeChunk]:

        if not source or not source.strip():
            return []

        language = language.lower()

        if language == "dotenv":
            units = self._parse_dotenv(source)

        elif language == "xml":
            units = self._parse_xml(source)

        elif language == "ini":
            units = self._parse_ini(source)

        else:
            raise ValueError(
                f"Unsupported configuration language: {language}"
            )

        return [
            self._create_chunk(
                content=content,
                name=name,
                context=context,
                file_path=file_path,
                language=language,
                repository_id=repository_id,
                start_line=start_line,
                end_line=end_line,
            )
            for name, context, content, start_line, end_line in units
        ]

    # --------------------------------------------------
    # INI / CFG
    # --------------------------------------------------

    def _parse_ini(self, source: str):

        # Validate syntax before extracting source-preserving chunks.
        parser = configparser.ConfigParser(
            interpolation=None,
            strict=False,
        )
        parser.optionxform = str

        try:
            parser.read_file(StringIO(source))
        except configparser.Error as exc:
            raise ValueError(
                f"Invalid INI/CFG file: {exc}"
            ) from exc

        lines = source.splitlines(keepends=True)

        groups = []
        current_name = "DEFAULT"
        current_lines = []
        current_start = 1

        for line_number, line in enumerate(lines, start=1):

            section_match = self.SECTION_PATTERN.match(
                line.rstrip("\r\n")
            )

            if section_match:

                trimmed_lines = self._trim_trailing_blank_lines(
                    current_lines
                )

                if trimmed_lines:
                    groups.append(
                        (
                            current_name,
                            current_start,
                            trimmed_lines,
                        )
                    )

                current_name = section_match.group(1).strip()
                current_start = line_number
                current_lines = [line]

            else:
                if not current_lines:
                    current_start = line_number

                current_lines.append(line)

        trimmed_lines = self._trim_trailing_blank_lines(
            current_lines
        )

        if trimmed_lines:
            groups.append(
                (current_name, current_start, trimmed_lines)
            )

        units = []

        for section, start_line, section_lines in groups:

            # Skip a section containing only whitespace.
            if not "".join(section_lines).strip():
                continue

            redacted_lines = self._redact_ini_lines(
                section_lines
            )

            content = "".join(redacted_lines)

            units.extend(
                self._split_unit(
                    name=section,
                    context=f"Section: {section}",
                    content=content,
                    start_line=start_line,
                )
            )

        return units

    def _redact_ini_lines(self, lines):

        result = []

        for line in lines:

            match = self.KEY_PATTERN.match(line)

            if match and self.SECRET_PATTERN.search(
                match.group(1).strip()
            ):
                ending = "\r\n" if line.endswith("\r\n") else (
                    "\n" if line.endswith("\n") else ""
                )
                line = (
                    f"{match.group(1).strip()} = [REDACTED]"
                    f"{ending}"
                )

            result.append(line)

        return result

    # --------------------------------------------------
    # DOTENV
    # --------------------------------------------------

    def _parse_dotenv(self, source: str):

        units = []

        for line_number, line in enumerate(
            source.splitlines(keepends=True),
            start=1,
        ):

            stripped = line.strip()

            if not stripped or stripped.startswith("#"):
                continue

            match = re.match(
                r"^(?:export\s+)?"
                r"([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$",
                stripped,
            )

            if not match:
                continue

            key, value = match.groups()

            if self.SECRET_PATTERN.search(key):
                value = "[REDACTED]"

            content = f"{key}={value}\n"

            units.extend(
                self._split_unit(
                    name=key,
                    context=f"Environment variable: {key}",
                    content=content,
                    start_line=line_number,
                )
            )

        return units

    # --------------------------------------------------
    # XML
    # --------------------------------------------------

    def _parse_xml(self, source: str):

        parser = expat.ParserCreate()

        stack = []
        root = None

        def start_element(name, attributes):

            nonlocal root

            node = XMLNode(
                tag=name,
                start_line=parser.CurrentLineNumber,
            )

            if stack:
                stack[-1].children.append(node)
            else:
                root = node

            stack.append(node)

        def end_element(name):

            node = stack.pop()
            node.end_line = parser.CurrentLineNumber

        parser.StartElementHandler = start_element
        parser.EndElementHandler = end_element

        try:
            parser.Parse(source, True)
        except expat.ExpatError as exc:
            raise ValueError(
                f"Invalid XML file: {exc}"
            ) from exc

        if root is None:
            return []

        source_lines = source.splitlines(keepends=True)

        # Index children independently when the root is a container.
        if root.children:

            units = []

            for index, child in enumerate(root.children, start=1):

                child_path = f"{root.tag}.{child.tag}[{index}]"

                units.extend(
                    self._xml_units(
                        node=child,
                        source_lines=source_lines,
                        path=child_path,
                        parent=root.tag,
                    )
                )

            return units

        # A root with no children is itself the useful unit.
        return self._xml_units(
            node=root,
            source_lines=source_lines,
            path=root.tag,
            parent=None,
        )

    def _xml_units(
        self,
        node: XMLNode,
        source_lines: list[str],
        path: str,
        parent: str | None,
    ):

        start = node.start_line
        end = max(start, node.end_line)

        content = "".join(
            source_lines[start - 1:end]
        )

        if len(content) <= self.max_chars:

            return [
                (
                    path,
                    parent or path,
                    content,
                    start,
                    end,
                )
            ]

        if node.children:

            units = []

            for index, child in enumerate(
                node.children,
                start=1,
            ):

                child_path = f"{path}.{child.tag}[{index}]"

                units.extend(
                    self._xml_units(
                        node=child,
                        source_lines=source_lines,
                        path=child_path,
                        parent=path,
                    )
                )

            return units

        return self._split_unit(
            name=path,
            context=f"XML element: {path}",
            content=content,
            start_line=start,
        )

    # --------------------------------------------------
    # HELPERS
    # --------------------------------------------------

    def _split_unit(
        self,
        name: str,
        context: str,
        content: str,
        start_line: int = 1,
    ):

        if len(content) <= self.max_chars:

            end_line = (
                start_line
                + max(0, len(content.splitlines()) - 1)
            )

            return [
                (
                    name,
                    context,
                    content,
                    start_line,
                    end_line,
                )
            ]

        lines = content.splitlines(keepends=True)

        units = []
        current_lines = []
        current_size = 0
        current_start = start_line
        current_line = start_line
        part_number = 1

        for line in lines:

            # Split a single extremely long line.
            if len(line) > self.max_chars:

                if current_lines:
                    units.append(
                        self._make_unit(
                            name,
                            context,
                            "".join(current_lines),
                            current_start,
                            current_line - 1,
                            part_number,
                        )
                    )
                    part_number += 1
                    current_lines = []
                    current_size = 0

                fragments = [
                    line[i:i + self.max_chars]
                    for i in range(0, len(line), self.max_chars)
                ]

                for fragment in fragments:

                    units.append(
                        self._make_unit(
                            name,
                            context,
                            fragment,
                            current_line,
                            current_line,
                            part_number,
                        )
                    )
                    part_number += 1

                current_line += 1
                current_start = current_line
                continue

            if (
                current_lines
                and current_size + len(line) > self.max_chars
            ):

                units.append(
                    self._make_unit(
                        name,
                        context,
                        "".join(current_lines),
                        current_start,
                        current_line - 1,
                        part_number,
                    )
                )

                part_number += 1
                current_lines = []
                current_size = 0
                current_start = current_line

            current_lines.append(line)
            current_size += len(line)
            current_line += 1

        if current_lines:

            units.append(
                self._make_unit(
                    name,
                    context,
                    "".join(current_lines),
                    current_start,
                    current_line - 1,
                    part_number,
                )
            )

        return units

    def _make_unit(
        self,
        name,
        context,
        content,
        start_line,
        end_line,
        part_number,
    ):

        return (
            f"{name}_part_{part_number}",
            context,
            content,
            start_line,
            end_line,
        )

    def _create_chunk(
        self,
        content: str,
        name: str,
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
            f"Element type: configuration\n"
            f"Section/Path: {context}\n"
            f"Lines: {start_line}-{end_line}\n"
            f"Chunk: {name}\n"
            f"Content:\n{content}"
        )

        return CodeChunk(
            chunk_id=str(uuid4()),
            repository_id=repository_id,
            file_path=file_path,
            element_type="configuration",
            name=name,
            qualified_name=f"{file_path}::{name}",
            parent_name=context,
            parent_type="configuration_section",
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

    def _trim_trailing_blank_lines(self, lines):
        lines = list(lines)

        while lines and not lines[-1].strip():
            lines.pop()

        return lines