
from dataclasses import dataclass
from pathlib import Path

from tree_sitter_language_pack import get_parser


@dataclass
class CodeElement:
    element_type: str
    name: str
    parent_name: str | None
    qualified_name: str
    start_line: int
    end_line: int
    source_code: str

    parent_type: str | None = None
    class_name: str | None = None
    parent_context: str | None = None
    class_context: str | None = None
    declaration: str | None = None


class CodeParser:

    TARGET_NODES = {
        "function_definition": "function",
        "class_definition": "class",
        "import_statement": "import",
        "import_from_statement": "import",
    }

    CLASS_ASSIGNMENT_NODES = {
        "assignment",
        "augmented_assignment",
        "type_alias_statement",
    }

    def __init__(self):
        self.parser = get_parser("python")

    def parse_source(self, source: str | bytes) -> list[CodeElement]:

        if isinstance(source, str):
            source = source.encode("utf-8")

        tree = self.parser.parse(source)

        if tree.root_node.has_error:
            print("Warning: Syntax errors detected.")

        elements = []

        self._extract_elements(
            node=tree.root_node,
            source=source,
            elements=elements,
        )

        return elements

    def parse_file(self, file_path: str) -> list[CodeElement]:

        source = Path(file_path).read_bytes()
        return self.parse_source(source)

    def _extract_class_context(self, class_node, source: bytes) -> str:

        body_node = class_node.child_by_field_name("body")

        if body_node is None:
            return ""

        context_parts = []
        docstring_found = False

        for statement in body_node.named_children:

            if statement.type in {"string", "concatenated_string"}:
                if not docstring_found:
                    context_parts.append(
                        source[
                            statement.start_byte:statement.end_byte
                        ].decode("utf-8")
                    )
                    docstring_found = True

            elif statement.type in self.CLASS_ASSIGNMENT_NODES:
                context_parts.append(
                    source[
                        statement.start_byte:statement.end_byte
                    ].decode("utf-8")
                )

        return "\n\n".join(context_parts)

    def _extract_elements(
        self,
        node,
        source,
        elements,
        parent_name=None,
        parent_type=None,
        parent_context=None,
        class_name=None,
        class_context=None,
        decorated_start_byte=None,
        decorated_start_line=None,
    ):

        current_parent = parent_name
        current_parent_type = parent_type
        current_parent_context = parent_context
        current_class_name = class_name
        current_class_context = class_context

        if node.type in self.TARGET_NODES:

            element_type = self.TARGET_NODES[node.type]

            if element_type in {"function", "class"}:

                name_node = node.child_by_field_name("name")

                name = (
                    name_node.text.decode("utf-8")
                    if name_node else "unknown"
                )

                qualified_name = (
                    f"{parent_name}.{name}"
                    if parent_name else name
                )

                source_start = (
                    decorated_start_byte
                    if decorated_start_byte is not None
                    else node.start_byte
                )

                start_line = (
                    decorated_start_line
                    if decorated_start_line is not None
                    else node.start_point.row + 1
                )

                body_node = node.child_by_field_name("body")

                declaration = (
                    source[source_start:body_node.start_byte]
                    .decode("utf-8")
                    .strip()
                    if body_node else ""
                )

                if element_type == "class":
                    current_class_name = name
                    current_class_context = (
                        self._extract_class_context(node, source)
                    )

                elements.append(
                    CodeElement(
                        declaration=declaration,
                        element_type=element_type,
                        name=name,
                        parent_name=parent_name,
                        qualified_name=qualified_name,
                        start_line=start_line,
                        end_line=node.end_point.row + 1,
                        source_code=source[
                            source_start:node.end_byte
                        ].decode("utf-8"),
                        parent_type=parent_type,
                        class_name=(
                            name if element_type == "class"
                            else class_name
                        ),
                        parent_context=parent_context,
                        class_context=(
                            current_class_context
                            if current_class_name
                            else None
                        ),
                    )
                )

                current_parent = qualified_name
                current_parent_type = element_type
                current_parent_context = declaration

            else:

                import_text = node.text.decode("utf-8").strip()

                elements.append(
                    CodeElement(
                        element_type="import",
                        name=import_text,
                        parent_name=parent_name,
                        qualified_name=import_text,
                        start_line=node.start_point.row + 1,
                        end_line=node.end_point.row + 1,
                        source_code=import_text,
                        parent_type=parent_type,
                        class_name=class_name,
                        parent_context=parent_context,
                        class_context=class_context,
                    )
                )

        if node.type == "decorated_definition":
            next_decorated_start = node.start_byte
            next_decorated_line = node.start_point.row + 1
        else:
            next_decorated_start = None
            next_decorated_line = None

        for child in node.named_children:

            self._extract_elements(
                node=child,
                source=source,
                elements=elements,
                parent_name=current_parent,
                parent_type=current_parent_type,
                parent_context=current_parent_context,
                class_name=current_class_name,
                class_context=current_class_context,
                decorated_start_byte=next_decorated_start,
                decorated_start_line=next_decorated_line,
            )
