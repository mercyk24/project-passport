"""Path rules. Everything that touches a repository goes through RepoFiles."""

import os
import stat
from pathlib import Path

from .config import Config
from .errors import AppError
from .secrets import is_sensitive_path

WINDOWS = os.name == "nt"


def is_link(path: str | Path) -> bool:
    return os.path.islink(path) or os.path.isjunction(path)


def path_key(path: Path) -> str:
    return os.path.normcase(str(path))


def _is_network(path: str) -> bool:
    return path.replace("/", "\\").startswith("\\\\")


def _looks_like_git(marker: Path) -> bool:
    if marker.is_dir():
        return (marker / "HEAD").is_file()
    if marker.is_file():
        with marker.open("rb") as handle:
            return handle.read(8) == b"gitdir: "
    return False


def find_repository(raw: str, config: Config) -> Path:
    """Validate a user-supplied path and return the root of its Git repository."""
    raw = raw.strip().strip('"')
    if not raw or "\0" in raw:
        raise AppError("path_not_found", 400)
    # Checked before any disk access: opening a network path can send Windows credentials.
    if _is_network(raw):
        raise AppError("path_not_allowed", 403)
    path = Path(raw).expanduser()
    if not path.is_absolute():
        raise AppError("path_not_absolute", 400)
    try:
        path = path.resolve(strict=True)
        if _is_network(str(path)):
            raise AppError("path_not_allowed", 403)
        if not path.is_dir():
            raise AppError("path_not_directory", 400)
        os.scandir(path).close()
        root = next((p for p in (path, *path.parents) if _looks_like_git(p / ".git")), None)
    except PermissionError as exc:
        raise AppError("path_not_accessible", 403) from exc
    except (OSError, ValueError, RuntimeError) as exc:
        raise AppError("path_not_found", 400) from exc
    for candidate in (path, root or path):
        if config.allowed_roots and not any(candidate.is_relative_to(r) for r in config.allowed_roots):
            raise AppError("path_not_allowed", 403)
    if root is None:
        raise AppError("repo_not_git", 400)
    return root


class RepoFiles:
    """Read-only access limited to regular files that are really inside the root."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._safe_dirs: dict[str, bool] = {"": True}

    def _directory_is_safe(self, relative: str) -> bool:
        known = self._safe_dirs.get(relative)
        if known is None:
            parent = relative.rpartition("/")[0]
            known = self._directory_is_safe(parent) and not is_link(self.root / relative)
            self._safe_dirs[relative] = known
        return known

    @staticmethod
    def _name_is_safe(relative: str) -> bool:
        parts = relative.split("/")
        if any(part in ("", ".", "..") for part in parts) or parts[0].lower() == ".git":
            return False
        return not (WINDOWS and any(c in relative for c in "\\:"))

    def size(self, relative: str) -> int | None:
        """Size of a regular file, or None for links, outside paths and non-files."""
        if not self._name_is_safe(relative) or not self._directory_is_safe(relative.rpartition("/")[0]):
            return None
        path = self.root / relative
        info = os.lstat(path)
        if not stat.S_ISREG(info.st_mode) or is_link(path):
            return None
        return info.st_size

    def read_text(self, relative: str, limit: int = 256 * 1024) -> str:
        if is_sensitive_path(relative) or self.size(relative) is None:
            raise AppError("path_not_allowed", 403)
        path = (self.root / relative).resolve(strict=True)
        if not path.is_relative_to(self.root):
            raise AppError("path_not_allowed", 403)
        with path.open("rb") as handle:
            return handle.read(limit).decode("utf-8-sig", errors="replace")
