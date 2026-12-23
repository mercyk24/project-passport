import os
import subprocess
from pathlib import Path

import pytest

from project_passport.config import Config

GIT_ENV = {
    **{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_DATE": "2026-01-05T10:00:00+0000",
    "GIT_COMMITTER_DATE": "2026-01-05T10:00:00+0000",
}


class Repo:
    """A throwaway repository driven by plain Git, as a user would."""

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "core.autocrlf", "false")
        self.user("Lan Nguyễn", "lan@example.invalid")

    def git(self, *args: str, **env: str) -> str:
        done = subprocess.run(
            ["git", *args], cwd=self.root, env={**GIT_ENV, **env}, capture_output=True, check=True
        )
        return done.stdout.decode("utf-8")

    def user(self, name: str, email: str) -> None:
        self.git("config", "user.name", name)
        self.git("config", "user.email", email)

    def write(self, path: str, text: str = "x\n") -> Path:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        return target

    def commit(self, message: str, when: str = "2026-01-05T10:00:00+0000") -> str:
        self.git("add", "-A")
        self.git(
            "commit", "-q", "--allow-empty", "-m", message, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when
        )
        return self.git("rev-parse", "HEAD").strip()


@pytest.fixture
def make_repo(tmp_path):
    return lambda name="repo": Repo(tmp_path / name)


@pytest.fixture
def config(tmp_path) -> Config:
    return Config(data_dir=tmp_path / "data")


@pytest.fixture
def app(config):
    from project_passport.main import create_app

    return create_app(config)


@pytest.fixture
def client(app):
    from fastapi.testclient import TestClient

    with TestClient(app, base_url="http://localhost:8765") as client:
        yield client


API = "/api/v1"


@pytest.fixture
def project(client, make_repo):
    """A linked and scanned project. Returns (project id, repository)."""
    repo = make_repo("shop")
    repo.write("README.md", "# Shop\n\nSells <b>tea</b>.\n")
    repo.write(
        "package.json", '{"name": "shop", "dependencies": {"react": "19"}, "scripts": {"test": "vitest"}}'
    )
    repo.write("src/app.ts")
    repo.write(".env", "TOKEN=planted-secret-1")
    repo.commit("Add shop token=planted-secret-22")
    made = client.post(f"{API}/projects", json={"name": "Cửa hàng", "repository_path": str(repo.root)})
    assert made.status_code == 201, made.text
    project_id = made.json()["id"]
    assert client.post(f"{API}/projects/{project_id}/scans").status_code == 201
    return project_id, repo
