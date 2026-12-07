import shutil
from pathlib import Path
from uuid import UUID


class WorkspaceService:

    def __init__(self, workspace: str = "workspace"):
        self.workspace = Path(workspace).resolve()

    def delete_repository(self, repository_id: UUID) -> bool:

        repository_path = (
            self.workspace / str(repository_id)
        ).resolve()

        # Prevent deletion outside the workspace.
        if repository_path.parent != self.workspace:
            raise ValueError("Invalid repository path.")

        if not repository_path.exists():
            return False

        if not repository_path.is_dir():
            raise ValueError("Repository path is not a directory.")

        shutil.rmtree(repository_path)

        return True