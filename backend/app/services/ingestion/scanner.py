
import subprocess

from dataclasses import dataclass
from pathlib import Path


SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx",
    ".java", ".cpp", ".c", ".h", ".hpp",
    ".go", ".rs", ".php",
    ".html", ".css", ".scss",
    ".json", ".md", ".mdx",
    ".yaml", ".yml", ".toml",
    ".sql", ".sh", ".bat", ".ps1",
    ".xml", ".ini", ".cfg",
    ".tf", ".hcl",
    ".graphql", ".gql",
    ".prisma",
    ".vue", ".svelte", ".astro",
    ".dockerignore", ".gitignore",
    ".editorconfig",
}

SUPPORTED_FILENAMES = {
    "Dockerfile",
    "Makefile",
    "Procfile",
    "Justfile",
    "requirements.txt",
    "Gemfile",
    "Rakefile",
    ".dockerignore",
    ".gitignore",
    ".editorconfig",
    ".env.example",
}

IGNORED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    ".next",
    ".idea",
    ".vscode",
    "coverage",
}

LANGUAGE_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".cpp": "cpp",
    ".c": "c",
    ".h": "c",
    ".hpp": "cpp",
    ".go": "go",
    ".rs": "rust",
    ".php": "php",
    ".html": "html",
    ".css": "css",
    ".scss": "scss",
    ".json": "json",
    ".md": "markdown",
    ".mdx": "markdown",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".sql": "sql",
    ".sh": "shell",
    ".bat": "batch",
    ".ps1": "powershell",
    ".xml": "xml",
     ".ini": "ini",
    ".cfg": "ini",
    ".tf": "terraform",
    ".hcl": "hcl",
    ".graphql": "graphql",
    ".gql": "graphql",
    ".prisma": "prisma",
    ".vue": "vue",
    ".svelte": "svelte",
    ".astro": "astro",
    ".dockerignore": "text",
    ".gitignore": "text",
    ".editorconfig": "text",
}


@dataclass
class FileRecord:
    relative_path: str
    extension: str
    language: str
    size: int


class RepositoryScanner:

    def __init__(self, max_file_size: int = 1024 * 1024):
        self.max_file_size = max_file_size

    def scan(self, repository_path: str) -> list[FileRecord]:

        root = Path(repository_path).resolve()

        if not root.is_dir():
            raise ValueError("Repository directory does not exist.")

        if not (root / ".git").is_dir():
            raise ValueError("Directory is not a Git repository.")

        command = [
            "git",
            "-C", str(root),
            "ls-files",
            "-z",
            "--cached",
            "--others",
            "--exclude-standard",
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                check=True,
                shell=False,
                timeout=30,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Git file discovery timed out.") from exc
        except FileNotFoundError as exc:
            raise RuntimeError("Git is not installed.") from exc
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(
                f"Git discovery failed: {exc.stderr.decode(errors='replace')}"
            ) from exc

        records = []

        paths = result.stdout.split(b"\0")

        for raw_path in paths:

            if not raw_path:
                continue

            relative_path = raw_path.decode(
                "utf-8", errors="surrogateescape"
            ).replace("\\", "/")

            parts = Path(relative_path).parts

            # Reject unwanted directories.
            if any(part in IGNORED_DIRECTORIES for part in parts):
                continue

            file_path = root.joinpath(*parts)

            # Reject symlinks, including symlinked parent directories.
            current = root
            unsafe_link = False

            for part in parts:
                current = current / part

                if current.is_symlink():
                    unsafe_link = True
                    break

            if unsafe_link:
                continue

            try:
                resolved = file_path.resolve(strict=True)

                if root not in resolved.parents:
                    continue

                if not resolved.is_file():
                    continue

                size = resolved.stat().st_size

            except (OSError, ValueError, RuntimeError):
                continue

            # File size filtering.
            if size == 0 or size > self.max_file_size:
                continue

            extension = file_path.suffix.lower()
            filename = file_path.name

            # Extension filtering.
            is_supported = (
                extension in SUPPORTED_EXTENSIONS
                or filename in SUPPORTED_FILENAMES
            )

            if not is_supported:
                continue

            # Basic binary detection.
            try:
                with file_path.open("rb") as file:
                    sample = file.read(8192)

                if b"\x00" in sample:
                    continue

            except OSError:
                continue

            if filename == ".env.example":
                language = "dotenv"
            else:
                language = LANGUAGE_MAP.get(
                    extension,
                    "text" if filename in SUPPORTED_FILENAMES else "unknown"
                )

            records.append(
                FileRecord(
                    relative_path=relative_path,
                    extension=extension,
                    language=language,
                    size=size,
                )
            )

        return records

    def read_file(
        self,
        repository_path: str,
        record: FileRecord
    ) -> str:

        root = Path(repository_path).resolve()
        file_path = root.joinpath(*Path(record.relative_path).parts)

        resolved = file_path.resolve(strict=True)

        if root not in resolved.parents or file_path.is_symlink():
            raise ValueError("Unsafe file path.")

        if not resolved.is_file():
            raise ValueError("Not a regular file.")

        if resolved.stat().st_size > self.max_file_size:
            raise ValueError("File exceeds maximum size.")

        content = resolved.read_bytes()

        if b"\x00" in content:
            raise ValueError("Binary file detected.")

        try:
            return content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("File is not valid UTF-8 text.") from exc
