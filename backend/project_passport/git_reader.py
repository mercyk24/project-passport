"""The only module that starts Git.

A repository's own config can name programs that Git runs, so a repository is untrusted input.
Only commands that were tested not to run such programs are allowed. In particular, `status` and
working-tree `diff` run clean filters and must never be added. See docs/SECURITY.md.
"""

import os
import shutil
import subprocess
from functools import cache
from pathlib import Path

from .errors import AppError

ALLOWED = frozenset({"ls-files", "log", "for-each-ref", "rev-parse", "rev-list", "symbolic-ref"})
_OVERRIDES = (
    "core.fsmonitor=false",
    f"core.hooksPath={os.devnull}",
    "core.untrackedCache=false",
    "core.quotePath=false",
    "log.showSignature=false",
    "log.showRoot=true",
    "log.follow=false",
    "gpg.program=false",
    "gpg.ssh.program=false",
    "gpg.x509.program=false",
    "color.ui=false",
    "protocol.allow=never",
)
_LOG_FLAGS = (
    "--no-ext-diff",
    "--no-textconv",
    "--no-renames",
    "--no-diff-merges",
    "--no-show-signature",
    "--no-color",
)


@cache
def git_program() -> str | None:
    found = shutil.which("git")
    return os.path.abspath(found) if found else None


def _environment(root: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(
        GIT_OPTIONAL_LOCKS="0",
        GIT_TERMINAL_PROMPT="0",
        GIT_NO_LAZY_FETCH="1",
        GIT_ALLOW_PROTOCOL="none",
        GIT_PAGER="",
        # Without this, a broken .git folder makes Git silently use a parent repository.
        GIT_CEILING_DIRECTORIES=str(root.parent),
        LC_ALL="C",
    )
    return env


class GitReader:
    def __init__(self, root: Path, timeout: float = 30.0) -> None:
        self.root = root
        self.timeout = timeout

    def _start(self, args: tuple[str, ...]) -> subprocess.CompletedProcess[bytes]:
        if args[0] not in ALLOWED:
            raise ValueError(f"git {args[0]} is not allowed")
        program = git_program()
        if program is None:
            raise AppError("git_not_installed", 503)
        if not self.root.is_dir():
            raise AppError("repo_missing", 409)
        command = [program, "--no-pager", "-C", str(self.root), f"--work-tree={self.root}"]
        for override in _OVERRIDES:
            command += ["-c", override]
        try:
            return subprocess.run(
                [*command, *args],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=self.timeout,
                env=_environment(self.root),
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise AppError("git_timeout", 503) from exc
        except OSError as exc:
            raise AppError("git_not_installed", 503) from exc

    def run(self, *args: str) -> bytes:
        result = self._start(args)
        if result.returncode == 0:
            return result.stdout
        if b"dubious ownership" in result.stderr:
            raise AppError("repo_unsafe_ownership", 409)
        raise AppError("repo_corrupt", 409)

    def log(self, *args: str) -> bytes:
        return self.run("log", *_LOG_FLAGS, *args)

    def verify(self) -> None:
        """Fail with a clear code if Git cannot open the repository."""
        if not (self.root / ".git").exists():
            raise AppError("repo_missing", 409)
        self.run("rev-parse", "--absolute-git-dir")

    def head(self) -> str | None:
        """Current commit, or None if there are no commits yet."""
        result = self._start(("rev-parse", "--verify", "--quiet", "HEAD^{commit}"))
        if result.returncode == 0:
            return result.stdout.decode().strip()
        self.verify()
        # An unborn branch has a symbolic HEAD whose ref does not exist. Anything else is damage.
        branch = self._start(("symbolic-ref", "--quiet", "HEAD"))
        if branch.returncode == 0:
            ref = branch.stdout.decode(errors="replace").strip()
            if not self.run("for-each-ref", "--count=1", "--format=%(refname)", ref).strip():
                return None
        raise AppError("repo_corrupt", 409)

    def branch(self) -> str | None:
        result = self._start(("symbolic-ref", "--quiet", "--short", "HEAD"))
        return result.stdout.decode(errors="replace").strip() if result.returncode == 0 else None

    def files(self) -> list[bytes]:
        """Tracked files plus untracked files that .gitignore does not exclude."""
        output = self.run("ls-files", "-z", "--cached", "--others", "--exclude-standard")
        return list(dict.fromkeys(p for p in output.split(b"\0") if p))
