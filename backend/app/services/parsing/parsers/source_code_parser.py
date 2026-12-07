
from app.services.parsing.code_parser import CodeElement
from app.services.parsing.parsers.language_registry import (
    LanguageRegistry,
)


LANGUAGE_NODES = {
    "python": {
        "functions": {"function_definition"},
        "classes": {"class_definition"},
        "interfaces": set(),
        "imports": {
            "import_statement",
            "import_from_statement",
        },
    },
    "javascript": {
        "functions": {"function_declaration"},
        "classes": {"class_declaration"},
        "interfaces": set(),
        "imports": {"import_statement"},
    },
    "typescript": {
        "functions": {"function_declaration"},
        "classes": {"class_declaration"},
        "interfaces": {
        "interface_declaration",
        },
        "type_aliases": {
            "type_alias_declaration",
        },
        "imports": {"import_statement"},
    },
}


class SourceCodeParser:

    def __init__(self):
        self.registry = LanguageRegistry()

    def parse_source(
        self,
        source: str,
        extension: str,
    ) -> list[CodeElement]:

        parser = self.registry.get_parser(extension)

        if parser is None:
            raise ValueError(
                f"Unsupported source extension: {extension}"
            )

        grammar = self._get_grammar(extension)
        rules = LANGUAGE_NODES[grammar]

        source_bytes = source.encode("utf-8")
        tree = parser.parse(source_bytes)

        elements = []

        self._visit(
            node=tree.root_node,
            source=source_bytes,
            elements=elements,
            rules=rules,
        )

        return elements

    def _get_grammar(self, extension):
        from app.services.parsing.parsers.language_registry import (
            LANGUAGE_GRAMMARS,
        )

        grammar = LANGUAGE_GRAMMARS.get(extension.lower())

        if grammar not in LANGUAGE_NODES:
            raise ValueError(
                f"Parser rules not implemented for: {grammar}"
            )

        return grammar

    def _get_name(self, node, source):
        name_node = node.child_by_field_name("name")

        if name_node is None:
            return "unknown"

        return source[
            name_node.start_byte:name_node.end_byte
        ].decode("utf-8")

    def _visit(
        self,
        node,
        source,
        elements,
        rules,
        parent_name=None,
        parent_type=None,
        class_name=None,
    ):

        node_type = node.type

        element_type = None
        name = None
        source_start = node.start_byte

        if node_type in rules["classes"]:
            element_type = "class"
            name = self._get_name(node, source)

        elif node_type in rules["functions"]:
            element_type = (
                "method" if parent_type == "class"
                else "function"
            )
            name = self._get_name(node, source)

        elif node_type == "method_definition":
            element_type = "method"
            name = self._get_name(node, source)

        elif node_type in rules["interfaces"]:
            element_type = "interface"
            name = self._get_name(node, source)

        elif node_type in rules.get("type_aliases", set()):
            element_type = "type_alias"
            name = self._get_name(node, source)

        elif node_type in rules["imports"]:
            element_type = "import"
            name = source[
                node.start_byte:node.end_byte
            ].decode("utf-8").strip()

        # JavaScript / TypeScript arrow functions.
        elif node_type == "variable_declarator":

            value_node = node.child_by_field_name("value")

            if (
                value_node is not None
                and value_node.type == "arrow_function"
            ):
                element_type = "function"
                name = self._get_name(node, source)

        if element_type:

            qualified_name = (
                f"{parent_name}.{name}"
                if parent_name
                else name
            )

            body_node = node.child_by_field_name("body")

            declaration = (
                source[
                    source_start:body_node.start_byte
                ].decode("utf-8").strip()
                if body_node
                else ""
            )

            elements.append(
                CodeElement(
                    element_type=element_type,
                    name=name,
                    parent_name=parent_name,
                    qualified_name=qualified_name,
                    start_line=node.start_point.row + 1,
                    end_line=node.end_point.row + 1,
                    source_code=source[
                        source_start:node.end_byte
                    ].decode("utf-8"),
                    parent_type=parent_type,
                    class_name=(
                        name if element_type == "class"
                        else class_name
                    ),
                    declaration=declaration,
                )
            )

            if element_type in {"class", "function"}:
                parent_name = qualified_name
                parent_type = element_type

            if element_type == "class":
                class_name = name

        for child in node.named_children:

            self._visit(
                node=child,
                source=source,
                elements=elements,
                rules=rules,
                parent_name=parent_name,
                parent_type=parent_type,
                class_name=class_name,
            )
