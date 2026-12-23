"""Runtime configuration, read once from environment variables."""

import os
from dataclasses import dataclass, field
from pathlib import Path

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def _split(value: str, separator: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in value.split(separator) if part.strip())


def _default_static_dir() -> Path:
    packaged = Path(__file__).parent / "static"
    if packaged.is_dir():
        return packaged
    return Path(__file__).resolve().parents[2] / "frontend" / "dist"


@dataclass(frozen=True)
class Config:
    data_dir: Path = field(default_factory=lambda: Path.home() / ".project-passport")
    database_url: str = ""
    allowed_roots: tuple[Path, ...] = ()
    allowed_hosts: frozenset[str] = LOOPBACK_HOSTS
    static_dir: Path = field(default_factory=_default_static_dir)
    max_files: int = 50_000
    scan_seconds: float = 60.0
    git_seconds: float = 30.0

    @property
    def url(self) -> str:
        return self.database_url or f"sqlite:///{(self.data_dir / 'passport.sqlite3').as_posix()}"

    @classmethod
    def from_env(cls) -> "Config":
        env = os.environ
        base = cls()
        return cls(
            data_dir=Path(env.get("PASSPORT_DATA_DIR") or base.data_dir).expanduser().resolve(),
            database_url=env.get("PASSPORT_DATABASE_URL", ""),
            allowed_roots=tuple(
                Path(p).expanduser().resolve()
                for p in _split(env.get("PASSPORT_ALLOWED_ROOTS", ""), os.pathsep)
            ),
            allowed_hosts=LOOPBACK_HOSTS
            | {h.lower() for h in _split(env.get("PASSPORT_ALLOWED_HOSTS", ""), ",")},
            max_files=int(env.get("PASSPORT_MAX_FILES") or base.max_files),
        )
