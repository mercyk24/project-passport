"""Path rules. Everything that touches a repository goes through RepoFiles."""

import codecs
import os
import re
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


_NETWORK_SETTING = re.compile(
    rb"^\s{0,99}(?:path|excludesfile|attributesfile|worktree|file)[ \t]{0,99}=[ \t]{0,99}\"?[\\/]{2}",
    re.I | re.M,
)


def reject_network_metadata(root: Path) -> None:
    """Refuse Git metadata that points at a network share.

    On Windows, merely opening such a path can send the user's credentials to that server.
    """
    marker = root / ".git"
    if marker.is_file():
        target = marker.read_bytes()[:4096].removeprefix(b"gitdir: ").strip().decode("utf-8", "replace")
        if _is_network(target):
            raise AppError("path_not_allowed", 403)
        marker = Path(target) if os.path.isabs(target) else root / target
    checks = (
        (marker / "config", _NETWORK_SETTING),
        (marker / "objects/info/alternates", re.compile(rb"^[\\/]{2}", re.M)),
    )
    for file, pattern in checks:
        if file.is_file() and pattern.search(file.read_bytes()[:1_000_000]):
            raise AppError("path_not_allowed", 403)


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
        if root:
            reject_network_metadata(root)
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
            data = handle.read(limit)
        # Windows PowerShell 5 writes UTF-16 when output is redirected into a file.
        utf16 = data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE))
        text = data.decode("utf-16" if utf16 else "utf-8-sig", errors="replace")
        if "\0" in text:
            # Wrongly decoded text would hide secrets from the redaction patterns.
            raise OSError("not a text file in a known encoding")
        return text
