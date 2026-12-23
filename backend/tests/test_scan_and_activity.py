import json
from dataclasses import replace
from datetime import date

import pytest

from project_passport import activity
from project_passport.errors import AppError
from project_passport.git_reader import GitReader
from project_passport.scanner import list_level, scan
from project_passport.secrets import is_sensitive_path, redact


@pytest.fixture
def sample(make_repo):
    repo = make_repo()
    repo.write(".gitignore", "node_modules/\nignored.log\n")
    repo.write("ignored.log")
    repo.write("node_modules/react/index.js")
    repo.write("README.md", "# My *App*\n\n![badge](x)\n\nA small [tool](http://x) for tests.\n")
    repo.write(".env", "TOKEN=planted-secret-1")
    repo.write("certs/server.key", "planted-secret-2")
    repo.write(
        "web/package.json",
        json.dumps(
            {
                "name": "web",
                "dependencies": {"react": "19"},
                "devDependencies": {"vitest": "5"},
                "scripts": {"dev": "vite", "deploy": "API_KEY=abc123def456 ./deploy"},
            }
        ),
    )
    repo.write("web/src/App.tsx", "export {}\n" * 10)
    repo.write("web/src/App.test.tsx")
    repo.write(
        "api/pyproject.toml",
        '[project]\nname="api"\nrequires-python=">=3.12"\ndependencies=["FastAPI>=0.1"]\n',
    )
    repo.write("api/main.py", "print()\n")
    repo.write("api/tests/test_main.py")
    repo.write("docs/Hướng dẫn.md")
    repo.write("Dockerfile", "FROM scratch\n")
    repo.commit("init")
    return repo


def test_scan_finds_expected_facts(sample, config):
    result = scan(sample.root, config)
    snap = result.snapshot
    paths = [f[0] for f in snap["files"]]
    assert "docs/Hướng dẫn.md" in paths
    assert not [p for p in paths if "ignored" in p or "node_modules" in p or ".env" in p or "key" in p]
    assert snap["counts"]["sensitive"] == 2
    assert result.complete and result.branch == "main" and result.head
    stack = {f["name"]: f for f in snap["stack"]}
    assert {"React", "Vitest", "FastAPI", "Docker"} <= stack.keys()
    assert stack["React"]["sources"] == ["web/package.json"]
    assert snap["readme"] == {"path": "README.md", "title": "My App", "excerpt": "A small tool for tests."}
    assert {t["path"] for t in snap["tests"]} == {"api/tests", "web/src"}
    assert {entry["name"] for entry in snap["languages"]} >= {"Python", "TypeScript"}
    assert snap["runtimes"][0]["version"] == ">=3.12"
    assert any(c["command"] == "npm run dev" and c["folder"] == "web" for c in snap["commands"])


def test_planted_secrets_never_reach_the_snapshot(sample, config):
    text = json.dumps(scan(sample.root, config).snapshot)
    assert "planted-secret" not in text
    assert "abc123def456" not in text


def test_tree_levels(sample, config):
    snap = scan(sample.root, config).snapshot
    top = list_level(snap, "")
    assert [e["name"] for e in top if e["type"] == "folder"] == ["api", "docs", "web"]
    assert [e["name"] for e in list_level(snap, "web/src")] == ["App.test.tsx", "App.tsx"]
    assert list_level(snap, "nowhere") == []


def test_empty_repository(make_repo, config):
    repo = make_repo()
    result = scan(repo.root, config)
    assert result.head is None and result.file_count == 0
    git = GitReader(repo.root)
    assert activity.commits(git) == ([], 0)
    assert activity.summary(git)["commits"] == 0
    assert activity.branches(git) == []


def test_malformed_manifests_become_warnings(make_repo, config):
    repo = make_repo()
    bad = {
        "package.json": "{oops",
        "a/package.json": "[]",
        "b/package.json": '{"scripts": 5, "dependencies": ["x"], "name": 3}',
        "pyproject.toml": "= nope",
        "c/pyproject.toml": '[project]\nscripts = 1\nlicense = {file="x"}\n',
        "x.csproj": '<!DOCTYPE a [<!ENTITY b "c">]><a/>',
        "Cargo.toml": "package = 3",
        "README.md": "",
    }
    for path, text in bad.items():
        repo.write(path, text)
    warned = {w["path"] for w in scan(repo.root, config).snapshot["warnings"]}
    assert warned == {"package.json", "a/package.json", "pyproject.toml", "x.csproj"}


def test_file_limit_marks_scan_incomplete(sample, config):
    result = scan(sample.root, replace(config, max_files=3))
    assert result.file_count == 3 and not result.complete


def test_deleted_tracked_file_is_skipped(sample, config):
    (sample.root / "Dockerfile").unlink()
    assert "Dockerfile" not in [f[0] for f in scan(sample.root, config).snapshot["files"]]


def test_commits_match_git(sample):
    sample.user("Bình", "binh@example.invalid")
    sample.write("api/main.py", "print()\nprint()\n")
    sample.commit("Sửa lỗi | tab\there token=abcdef123456", "2026-02-10T10:00:00+0000")
    sample.git("tag", "v1.0")
    sample.git("checkout", "-q", "-b", "feature/x")
    sample.git("mv", "Dockerfile", "Containerfile")
    sample.commit("rename", "2026-02-11T10:00:00+0000")
    sample.git("checkout", "-q", "main")
    sample.git("merge", "-q", "--no-ff", "-m", "merge it", "feature/x")
    git = GitReader(sample.root)
    items, total = activity.commits(git)
    assert total == int(sample.git("rev-list", "--count", "HEAD")) == 4
    assert {c["sha"] for c in items} == set(sample.git("log", "--format=%H").split())
    by_subject = {c["subject"]: c for c in items}
    fix = next(c for s, c in by_subject.items() if s.startswith("Sửa lỗi | tab\there"))
    assert "abcdef123456" not in fix["subject"]
    assert (fix["added"], fix["deleted"], fix["files"], fix["author"], fix["tags"]) == (
        1,
        0,
        1,
        "Bình",
        ["v1.0"],
    )
    assert by_subject["merge it"]["merge"]
    page, _ = activity.commits(git, limit=1, offset=1)
    assert page[0]["sha"] == items[1]["sha"]
    feature, count = activity.commits(git, branch="feature/x")
    assert count == 3 and feature[0]["subject"] == "rename"
    assert {b["name"] for b in activity.branches(git)} == {"main", "feature/x"}
    for bad in ("--all", "nope", "main --output=x"):
        with pytest.raises(AppError):
            activity.commits(git, branch=bad)


def test_summary(sample):
    sample.user("Lan N.", "LAN@example.invalid")
    sample.write("api/main.py", "1\n")
    sample.commit("two", "2026-01-12T10:00:00+0000")
    result = activity.summary(GitReader(sample.root), today=date(2026, 1, 14))
    assert result["commits"] == 2 and result["contributor_count"] == 1
    assert [w["commits"] for w in result["weeks"][-2:]] == [1, 1]
    assert len(result["weeks"]) == 52
    assert result["changed_files"][0]["path"] == "api/main.py"
    assert "@example" not in str(result)
    assert ".env" not in [f["path"] for f in result["changed_files"]]


def test_detached_head(sample):
    sample.git("checkout", "-q", "--detach")
    git = GitReader(sample.root)
    assert git.branch() is None and activity.commits(git)[1] == 1


@pytest.mark.parametrize(
    "path",
    [".env", "a/.env.local", "id_rsa", "deploy/id_ed25519.pub", "x.pem", ".npmrc", "secrets/a.txt", ".ssh/config",
     "gcp-credentials.json", "secrets.yaml", "prod.tfvars", "A/.ENV"],
)  # fmt: skip
def test_sensitive_names(path):
    assert is_sensitive_path(path)


@pytest.mark.parametrize(
    "path", [".env.example", "src/secrets.py", "README.md", "keyboard.ts", "environment.yml"]
)
def test_ordinary_names(path):
    assert not is_sensitive_path(path)


@pytest.mark.parametrize(
    "text",
    [
        "ghp_" + "a1B2" * 9,
        "postgres://user:s3cr3tpw@host/db",
        "PASSWORD=hunter2hunter2",
        'api_key: "abcd1234efgh"',
        "Authorization: Bearer abcdef0123456789",
        "-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----",
        "AKIA" + "ABCDEFGH12345678",
    ],
)
def test_redaction(text):
    cleaned, count = redact(f"before {text} after")
    assert count >= 1 and "[REDACTED]" in cleaned
    assert cleaned.startswith("before") and cleaned.endswith("after")
    assert redact(cleaned) == (cleaned, 0)


@pytest.mark.parametrize(
    "text",
    ["Token refresh is broken", "password: required", "Use secrets: inherit", "https://example.com:8080/a@b",
     "Rotate the API key: see docs", "npm run token", "tokens: number"],
)  # fmt: skip
def test_ordinary_text_is_kept(text):
    assert redact(text) == (text, 0)


def test_redaction_is_fast_on_hostile_text():
    import time

    start = time.perf_counter()
    for text in (
        "a" * 100_000,
        "token" * 20_000,
        "://" * 30_000,
        "password=" * 10_000,
        "-----BEGIN " * 9_000,
    ):
        redact(text)
    assert time.perf_counter() - start < 5


@pytest.mark.parametrize("encoding", ["utf-16-le", "utf-16-be"])
def test_utf16_files_are_read_and_redacted(make_repo, config, encoding):
    """Windows PowerShell 5 writes UTF-16 when output is redirected into a file."""
    repo = make_repo()
    files = {
        "README.md": "# Từ vựng\n\nỨng dụng học từ. password=planted-secret-9\n",
        "requirements.txt": "fastapi==0.1\r\n",
        "package.json": '{"name": "web", "scripts": {"go": "API_KEY=planted-secret-8 run"}}',
    }
    for path, text in files.items():
        repo.write(path).write_bytes(f"\ufeff{text}".encode(encoding))
    snap = scan(repo.root, config).snapshot
    assert snap["warnings"] == []
    assert snap["readme"]["title"] == "Từ vựng"
    assert snap["readme"]["excerpt"].startswith("Ứng dụng học từ.")
    assert "FastAPI" in {f["name"] for f in snap["stack"]}
    text = json.dumps(snap)
    assert "planted-secret" not in text and "\\u0000" not in text


def test_unknown_encoding_is_a_warning_not_a_fact(make_repo, config):
    repo = make_repo()
    repo.write("README.md").write_bytes("# Title\n\npassword=planted-secret-7\n".encode("utf-16-le"))
    snap = scan(repo.root, config).snapshot
    assert snap["readme"] is None
    assert snap["warnings"] == [{"code": "file_unreadable", "path": "README.md"}]


@pytest.mark.parametrize(
    ("sources", "expected"), [(["a.cpp"], "C++"), (["a.c"], "C"), (["a.c", "b.cpp"], "C")]
)
def test_header_language_follows_the_sources(make_repo, config, sources, expected):
    repo = make_repo()
    for path in ("include/a.h", *sources):
        repo.write(path)
    snap = scan(repo.root, config).snapshot
    assert list_level(snap, "include")[0]["language"] == expected
    assert expected in {x["name"] for x in snap["languages"]}
    if sources == ["a.cpp"]:
        assert [x["name"] for x in snap["languages"]] == ["C++"]


def test_packages_missed_in_real_projects(make_repo, config):
    repo = make_repo()
    repo.write("package.json", '{"dependencies": {"react-router-dom": "7"}}')
    repo.write(
        "T.csproj",
        '<Project><ItemGroup><PackageReference Include="xunit.v3"/>'
        '<PackageReference Include="Microsoft.EntityFrameworkCore"/></ItemGroup></Project>',
    )
    names = {f["name"] for f in scan(repo.root, config).snapshot["stack"]}
    assert names == {"React Router", "xUnit", "Entity Framework Core"}


def test_readme_excerpt_has_no_bold_markers(make_repo, config):
    repo = make_repo()
    repo.write("README.md", "# A\n\nFor **Learner** and __Admin__, not `__init__` or 2**3.\n")
    excerpt = scan(repo.root, config).snapshot["readme"]["excerpt"]
    assert excerpt == "For Learner and Admin, not `__init__` or 2**3."
