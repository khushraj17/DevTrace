
import os
import re
import shutil
import subprocess
import uuid

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


@dataclass
class Repository:
    repository_id: str
    owner: str
    name: str
    url: str
    local_path: Path
    commit_sha: str


class RepositoryLoader:

    def __init__(
        self,
        workspace: str = "workspace",
        timeout: int = 120
    ):
        self.workspace = Path(workspace).resolve()
        self.timeout = timeout

        self.workspace.mkdir(
            parents=True,
            exist_ok=True
        )

    def validate_url(self, url: str) -> tuple[str, str]:

        if not isinstance(url, str) or len(url) > 2048:
            raise ValueError("Invalid repository URL.")

        parsed = urlparse(url.strip())

        # Only HTTPS GitHub URLs are allowed.
        if (
            parsed.scheme != "https"
            or parsed.hostname != "github.com"
            or parsed.port is not None
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Only HTTPS GitHub URLs are supported.")

        parts = parsed.path.strip("/").split("/")

        if len(parts) != 2:
            raise ValueError("Expected URL format: owner/repository.")

        owner, name = parts

        if name.endswith(".git"):
            name = name[:-4]

        # GitHub repository naming rules.
        pattern = r"^[A-Za-z0-9_.-]+$"

        if not re.fullmatch(pattern, owner):
            raise ValueError("Invalid GitHub owner.")

        if not re.fullmatch(pattern, name):
            raise ValueError("Invalid repository name.")

        if owner in {".", ".."} or name in {".", ".."}:
            raise ValueError("Invalid repository path.")

        return owner, name

    def clone(self, url: str) -> Repository:

        owner, name = self.validate_url(url)

        repository_id = str(uuid.uuid4())

        destination = (
            self.workspace / repository_id
        ).resolve()

        # Ensure the clone destination stays inside workspace.
        if self.workspace not in destination.parents:
            raise ValueError("Invalid workspace destination.")

        clone_url = f"https://github.com/{owner}/{name}.git"

        command = [
            "git",
            "-c", "protocol.file.allow=never",
            "-c", "http.followRedirects=false",
            "clone",
            "--depth", "1",
            "--single-branch",
            "--no-recurse-submodules",
            clone_url,
            str(destination)
        ]

        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        env["GIT_CONFIG_GLOBAL"] = os.devnull

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
                shell=False,
                env=env
            )

            if result.returncode != 0:
                raise RuntimeError(
                    f"Git clone failed: {result.stderr.strip()}"
                )

            if not (destination / ".git").is_dir():
                raise RuntimeError("Clone verification failed.")
            commit_result = subprocess.run(
                [
                    "git",
                    "-C", str(destination),
                    "rev-parse", "HEAD"
                ],
                capture_output=True,
                text=True,
                check=True,
                timeout=15,
                shell=False,
                env=env,
            )

            commit_sha = commit_result.stdout.strip()

            return Repository(
                repository_id=repository_id,
                owner=owner,
                name=name,
                url=clone_url,
                local_path=destination,
                commit_sha=commit_sha,
            )

        except subprocess.TimeoutExpired as exc:
            shutil.rmtree(destination, ignore_errors=True)

            raise RuntimeError(
                "Repository cloning timed out."
            ) from exc

        except FileNotFoundError:
            raise RuntimeError(
                "Git is not installed or unavailable in PATH."
            )

        except Exception:
            if destination.exists():
                shutil.rmtree(destination, ignore_errors=True)
            raise
