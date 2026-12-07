
from tree_sitter_language_pack import get_parser


LANGUAGE_GRAMMARS = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".java": "java",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".hpp": "cpp",
    ".go": "go",
    ".rs": "rust",
    ".php": "php",
    ".rb": "ruby",
    ".cs": "c_sharp",
}


class LanguageRegistry:

    def __init__(self):
        self._parsers = {}

    def get_parser(self, extension: str):
        grammar = LANGUAGE_GRAMMARS.get(extension.lower())

        if grammar is None:
            return None

        if grammar not in self._parsers:
            self._parsers[grammar] = get_parser(grammar)

        return self._parsers[grammar]
