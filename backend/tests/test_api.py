import hashlib
import io
import json
import sqlite3
import zipfile

import httpx
import pytest
from fastapi.testclient import TestClient

from project_passport import cli
from project_passport.config import Config
from project_passport.db import DatabaseDamaged, make_engine, prepare_database
from project_passport.main import create_app

from .conftest import API


def code(response):
    return response.status_code, response.json()["error"]["code"]


# --- projects ---------------------------------------------------------------------------------


def test_project_lifecycle_never_touches_the_repository(client, project):
    pid, repo = project
    files = sorted(p for p in repo.root.rglob("*") if p.is_file())
    url = f"{API}/projects/{pid}"
    edited = client.patch(url, json={"status": "paused", "current_focus": "Payments"}).json()
    assert (edited["status"], edited["current_focus"], edited["name"]) == ("paused", "Payments", "Cửa hàng")
    client.post(f"{url}/archive")
    assert client.get(f"{API}/projects").json()["total"] == 0
    assert client.get(f"{API}/projects?archived=true").json()["total"] == 1
    client.post(f"{url}/unarchive")
    assert client.get(f"{API}/projects?q=CỬA").status_code == 200
    assert client.get(f"{API}/projects?q=hàng").json()["total"] == 1
    assert client.get(f"{API}/projects?q=%25").json()["total"] == 0
    client.post(f"{url}/tasks", json={"title": "t"})
    client.post(f"{url}/documents/ROADMAP/generate", json={})
    client.post(f"{url}/handover/export", json={"format": "zip"})
    assert client.delete(url).status_code == 204
    assert code(client.get(url)) == (404, "not_found")
    assert sorted(p for p in repo.root.rglob("*") if p.is_file()) == files


def test_removing_a_project_removes_all_of_its_rows(client, project, config):
    pid, _ = project
    client.post(f"{API}/projects/{pid}/tasks", json={"title": "t"})
    client.post(f"{API}/projects/{pid}/documents/ROADMAP/generate", json={})
    client.delete(f"{API}/projects/{pid}")
    with sqlite3.connect(config.data_dir / "passport.sqlite3") as db:
        for table in ("projects", "repositories", "scans", "tasks", "documents"):
            assert db.execute(f"select count(*) from {table}").fetchone() == (0,), table


def test_project_errors(client, project, tmp_path):
    pid, repo = project
    assert code(client.post(f"{API}/projects", json={"name": "  "})) == (422, "invalid_input")
    assert code(client.patch(f"{API}/projects/{pid}", json={"name": None})) == (422, "invalid_input")
    assert code(client.patch(f"{API}/projects/{pid}", json={"unknown": 1})) == (422, "invalid_input")
    again = client.post(f"{API}/projects", json={"name": "b", "repository_path": str(repo.root / "src")})
    assert code(again) == (409, "repo_already_added")
    missing = client.post(f"{API}/projects", json={"name": "b", "repository_path": str(tmp_path / "no")})
    assert code(missing) == (400, "path_not_found")
    assert client.get(f"{API}/projects").json()["total"] == 1, "a failed creation must leave nothing behind"
    assert code(client.get(f"{API}/projects/99999999999999999999")) == (422, "invalid_input")


def test_project_without_repository(client):
    pid = client.post(f"{API}/projects", json={"name": "Idea"}).json()["id"]
    url = f"{API}/projects/{pid}"
    assert code(client.post(f"{url}/scans")) == (409, "repo_not_linked")
    assert code(client.get(f"{url}/tree")) == (409, "scan_required")
    assert client.get(f"{url}/scans/latest").json()["scan"] is None
    assert client.get(f"{url}/scans").json()["total"] == 0
    preview = client.post(f"{url}/handover/preview", json={}).json()
    assert not preview["has_scan"] and "No repository scan" in preview["markdown"]


def test_scan_state_follows_the_repository(client, project):
    pid, repo = project
    url = f"{API}/projects/{pid}"
    latest = client.get(f"{url}/scans/latest").json()
    assert not latest["stale"] and "files" not in latest["snapshot"]
    assert client.get(f"{url}/tree?path=src").json()["items"][0]["name"] == "app.ts"
    repo.commit("move on")
    assert client.get(f"{url}/scans/latest").json()["stale"]
    assert "moved to commit" in client.post(f"{url}/handover/preview", json={}).json()["markdown"]
    client.post(f"{url}/scans")
    assert not client.get(f"{url}/scans/latest").json()["stale"]
    (repo.root / ".git").rename(repo.root / "gone")
    latest = client.get(f"{url}/scans/latest").json()
    assert latest["repository_error"] == "repo_missing" and latest["scan"]
    assert code(client.post(f"{url}/scans")) == (409, "repo_missing")
    assert code(client.get(f"{url}/git/commits")) == (409, "repo_missing")


def test_changing_and_unlinking_the_repository(client, project, make_repo):
    pid, _ = project
    other = make_repo("other")
    url = f"{API}/projects/{pid}"
    changed = client.put(f"{url}/repository", json={"path": str(other.root)})
    assert changed.json()["repository"]["root_path"].endswith("other")
    assert client.get(f"{url}/scans/latest").json()["scan"] is None, (
        "old facts must not describe the new folder"
    )
    assert client.post(f"{url}/scans").status_code == 201
    assert client.delete(f"{url}/repository").json()["repository"] is None


def test_old_scans_are_removed(client, project):
    pid, _ = project
    client.post(f"{API}/projects/{pid}/documents/TESTING/generate", json={})
    for _ in range(22):
        client.post(f"{API}/projects/{pid}/scans")
    assert client.get(f"{API}/projects/{pid}/scans").json()["total"] == 21  # 20 plus the one a document uses


def test_git_endpoints(client, project):
    pid, repo = project
    url = f"{API}/projects/{pid}/git"
    assert client.get(f"{url}/commits").json()["total"] == 1
    assert client.get(f"{url}/summary").json()["contributor_count"] == 1
    assert client.get(f"{url}/branches").json()["items"][0]["name"] == "main"
    assert code(client.get(f"{url}/commits?branch=--all")) == (404, "branch_not_found")
    assert "@example" not in client.get(f"{url}/summary").text


# --- knowledge --------------------------------------------------------------------------------

RECORDS = {
    "tasks": ({"title": "T", "priority": "high"}, {"status": "done"}, {"status": "nope"}),
    "issues": (
        {"title": "I", "kind": "known_issue", "workaround": "w"},
        {"severity": "critical"},
        {"kind": None},
    ),
    "decisions": ({"title": "D", "decided_on": "2026-01-02"}, {"decided_on": None}, {"decided_on": "x"}),
    "notes": ({"title": "N", "body": "b"}, {"body": "c"}, {"title": ""}),
    "milestones": ({"title": "M", "due_date": "2026-05-01"}, {"status": "completed"}, {"status": None}),
}


@pytest.mark.parametrize("name", RECORDS)
def test_record_lifecycle(client, project, name):
    pid, _ = project
    create, change, bad = RECORDS[name]
    url = f"{API}/projects/{pid}/{name}"
    made = client.post(url, json=create)
    assert made.status_code == 201 and create.items() <= made.json().items()
    item = f"{url}/{made.json()['id']}"
    assert change.items() <= client.patch(item, json=change).json().items()
    assert code(client.patch(item, json=bad)) == (422, "invalid_input")
    other = client.post(f"{API}/projects", json={"name": "other"}).json()["id"]
    foreign = f"{API}/projects/{other}/{name}/{made.json()['id']}"
    assert code(client.patch(foreign, json=change)) == (404, "not_found")
    assert code(client.delete(foreign)) == (404, "not_found")
    assert client.get(url).json()["total"] == 1
    assert client.delete(item).status_code == 204
    assert client.get(url).json() == {"items": [], "total": 0}


def test_links_between_records(client, project):
    pid, _ = project
    url = f"{API}/projects/{pid}"
    other = client.post(f"{API}/projects", json={"name": "other"}).json()["id"]
    foreign = client.post(f"{API}/projects/{other}/milestones", json={"title": "x"}).json()["id"]
    assert code(client.post(f"{url}/tasks", json={"title": "t", "milestone_id": foreign})) == (
        422,
        "invalid_link",
    )
    mine = client.post(f"{url}/milestones", json={"title": "x"}).json()["id"]
    task = client.post(f"{url}/tasks", json={"title": "t", "milestone_id": mine}).json()
    client.delete(f"{url}/milestones/{mine}")
    assert client.get(f"{url}/tasks").json()["items"][0]["milestone_id"] is None
    assert client.get(f"{url}/tasks?status=done").json()["total"] == 0
    assert task["milestone_id"] == mine
    decision = client.post(f"{url}/decisions", json={"title": "d"}).json()["id"]
    itself = client.patch(f"{url}/decisions/{decision}", json={"superseded_by_id": decision})
    assert code(itself) == (422, "invalid_link")


def test_dashboard(client, project):
    pid, _ = project
    client.post(f"{API}/projects/{pid}/tasks", json={"title": "later"})
    client.post(f"{API}/projects/{pid}/tasks", json={"title": "now", "status": "in_progress"})
    client.post(f"{API}/projects/{pid}/issues", json={"title": "bug", "severity": "critical"})
    data = client.get(f"{API}/dashboard").json()
    assert (data["projects"], data["open_tasks"], data["open_issues"]) == (1, 2, 1)
    assert [t["title"] for t in data["tasks"]] == ["now", "later"]
    client.post(f"{API}/projects/{pid}/archive")
    assert client.get(f"{API}/dashboard").json()["open_tasks"] == 0


# --- documents and handover -------------------------------------------------------------------


def test_every_document_in_both_languages(client, project):
    pid, _ = project
    base = f"{API}/projects/{pid}/documents"
    kinds = [d["kind"] for d in client.get(base).json()["items"]]
    assert len(kinds) == 8
    for language in ("en", "vi"):
        for kind in kinds:
            made = client.post(f"{base}/{kind}/generate", json={"language": language})
            assert made.status_code == 200, made.text
            content = made.json()["content"]
            assert "planted-secret" not in content
            for leftover in ("meta.", "label.", "h.", "{count}", "{date}", "None"):
                assert f" {leftover}" not in content and f"{leftover}g" not in content.split("\n")[0]
    vi = client.get(f"{base}/PROJECT_OVERVIEW?language=vi").json()["content"]
    assert "Tổng quan dự án" in vi and "Đã xác minh: `package.json`" in vi
    assert "Sells &lt;b>tea" in vi, "repository HTML must be neutralised"
    archive = zipfile.ZipFile(io.BytesIO(client.get(f"{base}/export?language=vi").content))
    assert len(archive.namelist()) == 8
    one = client.get(f"{base}/export?language=en&kind=TESTING")
    assert "vitest" in one.text and "TESTING.md" in one.headers["content-disposition"]


def test_user_text_survives_regeneration(client, project):
    pid, _ = project
    url = f"{API}/projects/{pid}/documents/ARCHITECTURE"
    content = client.post(f"{url}/generate", json={}).json()["content"]
    client.put(url, json={"content": "INTRO\n\n" + content + "\nMY NOTES\n"})
    client.post(f"{API}/projects/{pid}/decisions", json={"title": "Use Redis"})
    again = client.post(f"{url}/generate", json={}).json()["content"]
    assert again.startswith("INTRO\n") and again.endswith("MY NOTES\n") and "Use Redis" in again

    client.put(url, json={"content": again.replace("Use Redis", "Use Valkey")})
    assert client.get(f"{API}/projects/{pid}/documents").json()["items"][1]["edited"]
    assert code(client.post(f"{url}/generate", json={})) == (409, "document_has_edits")
    replaced = client.post(f"{url}/generate", json={"replace_edits": True}).json()["content"]
    assert "Use Redis" in replaced and "MY NOTES" in replaced
    assert "Use Valkey" in client.get(f"{url}/revisions").json()["items"][0]["content"]

    client.put(url, json={"content": "Only my own text"})
    assert code(client.post(f"{url}/generate", json={})) == (409, "document_has_edits")
    kept = client.post(f"{url}/generate", json={"replace_edits": True}).json()["content"]
    assert kept.rstrip().endswith("Only my own text")


def test_records_cannot_break_document_markers(client, project):
    pid, _ = project
    url = f"{API}/projects/{pid}"
    marker = "<!-- passport:end generated -->"
    client.post(f"{url}/decisions", json={"title": marker, "context": f"x\n{marker}\n# Fake"})
    for _ in range(2):
        content = client.post(f"{url}/documents/ARCHITECTURE/generate", json={})
        assert content.status_code == 200
        assert content.json()["content"].count(marker) == 1


def test_handover_package(client, project):
    pid, _ = project
    url = f"{API}/projects/{pid}"
    client.patch(
        url, json={"current_focus": "Trả góp", "description": "db postgres://u:planted-secret-3@h/x"}
    )
    client.post(f"{url}/tasks", json={"title": "Low", "priority": "low"})
    client.post(f"{url}/tasks", json={"title": "Doing", "status": "in_progress"})
    client.post(f"{url}/issues", json={"title": "Crash", "severity": "critical"})
    client.post(f"{url}/decisions", json={"title": "Use SQLite", "decision": "Yes"})
    client.post(f"{url}/notes", json={"title": "From model", "body": "guess", "origin": "ai"})
    client.post(f"{url}/documents/ROADMAP/generate", json={"language": "vi"})
    options = {"language": "vi"}
    preview = client.post(f"{url}/handover/preview", json=options).json()
    assert preview["redactions"] >= 1
    text = preview["markdown"]
    order = [text.index(x) for x in ("1. Tiếp tục công việc: Doing", "2. Xử lý vấn đề: Crash", "3. Bắt đầu")]
    assert order == sorted(order)
    assert "From model (Do AI tạo)" in text and "Trả góp" in text and "Use SQLite" in text
    exported = client.post(f"{url}/handover/export", json={**options, "format": "zip"})
    assert "filename*=UTF-8''C%E1%BB%ADa" in exported.headers["content-disposition"]
    archive = zipfile.ZipFile(io.BytesIO(exported.content))
    assert set(archive.namelist()) == {"HANDOVER.md", "context.json", "HOW_TO_USE.md", "documents/ROADMAP.md"}
    assert archive.read("HANDOVER.md").decode() == text
    for name in archive.namelist():
        assert b"planted-secret" not in archive.read(name)
        assert b"@example" not in archive.read(name)
    context = json.loads(archive.read("context.json"))
    assert context["next_actions"][0] == {"action": "continue_task", "title": "Doing"}
    assert context["source"]["stale"] is False and context["stack"][0]["confidence"] == "verified"
    small = client.post(f"{url}/handover/export", json={"format": "markdown", "include_notes": False})
    assert "From model" not in small.text
    logged = client.get(f"{url}/handover/exports").json()
    assert logged["total"] == 2 and logged["items"][0]["format"] == "markdown"


# --- request protection -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("headers", "expected"),
    [
        ({"host": "evil.example"}, "host_not_allowed"),
        ({"host": "localhost.evil.example"}, "host_not_allowed"),
        ({"origin": "https://evil.example"}, "cross_site_request"),
        ({"origin": "null"}, "cross_site_request"),
        ({"origin": "http://localhost:3000"}, "cross_site_request"),
        ({"sec-fetch-site": "cross-site"}, "cross_site_request"),
        ({"sec-fetch-site": "same-site"}, "cross_site_request"),
    ],
)
def test_other_websites_are_refused(client, headers, expected):
    assert code(client.get(f"{API}/projects", headers=headers)) == (403, expected)
    assert code(client.post(f"{API}/projects", json={"name": "x"}, headers=headers)) == (403, expected)


def test_own_pages_are_accepted(client):
    own = {"origin": "http://localhost:8765", "sec-fetch-site": "same-origin"}
    response = client.post(f"{API}/projects", json={"name": "x"}, headers=own)
    assert response.status_code == 201
    assert "default-src 'self'" in response.headers["content-security-policy"]
    assert "access-control-allow-origin" not in response.headers


def test_oversized_and_wrong_type_requests(client):
    assert code(client.post(f"{API}/projects", content=b"x" * (3 * 1024 * 1024 + 1)))[0] == 413
    plain = client.post(f"{API}/projects", content='{"name":"x"}', headers={"content-type": "text/plain"})
    assert plain.status_code == 422


def test_static_files_stay_inside_their_folder(tmp_path):
    static = tmp_path / "static"
    static.mkdir()
    (static / "index.html").write_text("INDEX")
    (tmp_path / "private.txt").write_text("PRIVATE")
    with TestClient(
        create_app(Config(data_dir=tmp_path / "d", static_dir=static)), base_url="http://localhost"
    ) as c:
        assert c.get("/projects/3").text == "INDEX"
        for path in ("/../private.txt", "/%2e%2e/private.txt", "/..%2fprivate.txt", "/..%5cprivate.txt"):
            assert "PRIVATE" not in c.get(path).text
        assert c.get("/api/v1/nothing").status_code == 404
        assert c.get("/assets/missing.js").status_code == 404


# --- settings and AI --------------------------------------------------------------------------


def ollama(calls, models, answer="Tóm tắt", status=200):
    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": models})
        return httpx.Response(status, json={"response": answer})

    return httpx.MockTransport(handle)


def test_ai_is_off_by_default_and_sends_nothing(client, project, app):
    pid, _ = project
    calls = []
    app.state.ai_transport = ollama(calls, [])
    assert client.get(f"{API}/settings").json()["ai_enabled"] is False
    assert client.get(f"{API}/ai/status").json()["state"] == "disabled"
    assert code(client.post(f"{API}/projects/{pid}/ai/prompt", json={})) == (409, "ai_disabled")
    assert code(client.post(f"{API}/projects/{pid}/ai/summary", json={"prompt": "x"})) == (409, "ai_disabled")
    client.post(f"{API}/projects/{pid}/handover/export", json={})
    assert calls == []


def test_ai_summary(client, project, app):
    pid, _ = project
    calls = []
    app.state.ai_transport = ollama(
        calls, [{"name": "local"}, {"name": "big:cloud"}, {"name": "x", "remote_host": "h"}]
    )
    client.patch(f"{API}/settings", json={"ai_enabled": True})
    status = client.get(f"{API}/ai/status").json()
    assert [m["cloud"] for m in status["models"]] == [False, True, True]
    prompt = client.post(f"{API}/projects/{pid}/ai/prompt", json={"language": "vi"}).json()["prompt"]
    assert "tiếng Việt" in prompt and "planted-secret" not in prompt
    summary = f"{API}/projects/{pid}/ai/summary"
    assert code(client.post(summary, json={"prompt": prompt})) == (409, "ai_model_missing")
    client.patch(f"{API}/settings", json={"ai_model": "local"})
    answer = client.post(summary, json={"prompt": prompt + " password=planted-secret-4"}).json()
    assert answer == {"text": "Tóm tắt", "origin": "ai", "model": "local"}
    assert b"planted-secret" not in calls[-1].content
    before = len([c for c in calls if c.method == "POST"])
    client.patch(f"{API}/settings", json={"ai_model": "big:cloud"})
    assert code(client.post(summary, json={"prompt": "x"})) == (403, "ai_remote_not_allowed")
    assert len([c for c in calls if c.method == "POST"]) == before


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("http://192.168.1.5:11434", (403, "ai_remote_not_allowed")),
        ("http://127.0.0.1.evil.example", (403, "ai_remote_not_allowed")),
        ("http://user:pw@localhost", (422, "ai_bad_address")),
        ("file:///etc/passwd", (422, "ai_bad_address")),
    ],
)
def test_ai_addresses(client, url, expected):
    assert code(client.patch(f"{API}/settings", json={"ai_enabled": True, "ai_base_url": url})) == expected
    assert client.get(f"{API}/settings").json()["ai_enabled"] is False


def test_ai_long_text_is_never_cut_silently(client, project, app):
    """Ollama drops the start of a long prompt, where our instructions are, unless told not to."""
    pid, _ = project
    sent = []

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "local"}]})
        sent.append(json.loads(request.content))
        if len(sent[-1]["prompt"]) > 50_000:
            error = (
                "request (31000 tokens) exceeds the available context size (8192 tokens), try increasing it"
            )
            return httpx.Response(400, json={"error": error})
        return httpx.Response(200, json={"response": "ok"})

    app.state.ai_transport = httpx.MockTransport(handle)
    client.patch(f"{API}/settings", json={"ai_enabled": True, "ai_model": "local"})
    summary = f"{API}/projects/{pid}/ai/summary"
    for size in (10, 24_000):
        assert client.post(summary, json={"prompt": "a " * (size // 2)}).status_code == 200
        assert sent[-1]["truncate"] is False
        assert sent[-1]["options"]["num_ctx"] >= max(4096, size // 2)
    assert code(client.post(summary, json={"prompt": "a " * 30_000})) == (413, "ai_prompt_too_long")


def test_ai_unreachable_is_reported(client, app):
    client.patch(f"{API}/settings", json={"ai_enabled": True, "ai_base_url": "http://127.0.0.1:1"})
    status = client.get(f"{API}/ai/status").json()
    assert (status["state"], status["error"]) == ("unavailable", "ai_unavailable")


def test_damaged_setting_is_ignored(client, config):
    client.patch(f"{API}/settings", json={"theme": "dark", "language": "vi"})
    with sqlite3.connect(config.data_dir / "passport.sqlite3") as db:
        db.execute("update settings set value = '\"purple\"' where key = 'theme'")
    settings = client.get(f"{API}/settings").json()
    assert (settings["theme"], settings["language"]) == ("system", "vi")


# --- database ---------------------------------------------------------------------------------


def test_damaged_database_is_left_alone(config, monkeypatch, capsys):
    config.data_dir.mkdir()
    file = config.data_dir / "passport.sqlite3"
    file.write_bytes(b"this is not a database" * 500)
    before = hashlib.sha256(file.read_bytes()).digest()
    engine = make_engine(config)
    with pytest.raises(DatabaseDamaged):
        prepare_database(engine)
    engine.dispose()
    monkeypatch.setenv("PASSPORT_DATA_DIR", str(config.data_dir))
    monkeypatch.setattr("sys.argv", ["project-passport", "--no-browser"])
    assert cli.main() == 1
    assert "damaged" in capsys.readouterr().err
    assert hashlib.sha256(file.read_bytes()).digest() == before


def test_damaged_snapshot_gives_a_clear_error(client, project, config):
    pid, _ = project
    with sqlite3.connect(config.data_dir / "passport.sqlite3") as db:
        db.execute("update scans set snapshot = '[]'")
    assert code(client.get(f"{API}/projects/{pid}/scans/latest")) == (409, "scan_damaged")
    client.post(f"{API}/projects/{pid}/scans")
    assert client.get(f"{API}/projects/{pid}/scans/latest").status_code == 200


def test_migrations_match_the_models(config):
    from alembic.autogenerate import compare_metadata
    from alembic.runtime.migration import MigrationContext

    from project_passport.models import Base

    engine = make_engine(config)
    prepare_database(engine)
    prepare_database(engine)  # running again is harmless
    with engine.connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
    engine.dispose()


def test_public_address_is_refused(monkeypatch, capsys):
    monkeypatch.delenv("PASSPORT_ALLOW_REMOTE_BIND", raising=False)
    monkeypatch.setattr("sys.argv", ["project-passport", "--host", "0.0.0.0"])
    assert cli.main() == 2
    assert "no sign-in" in capsys.readouterr().err


def test_translations_have_the_same_keys():
    import re

    from project_passport.texts import table, text

    en, vi = table("en"), table("vi")
    assert en.keys() == vi.keys()
    for key in en:
        assert set(re.findall(r"\{\w+\}", en[key])) == set(re.findall(r"\{\w+\}", vi[key])), key
    assert text("vi", "not.there") == "not.there"


def test_api_reference_lists_every_path(app):
    from pathlib import Path

    page = (Path(__file__).parents[2] / "docs" / "API_REFERENCE.md").read_text("utf-8")
    for path in app.openapi()["paths"]:
        short = path.removeprefix(API).replace("{project_id}", "{id}")
        for name in ("tasks", "issues", "decisions", "notes", "milestones"):
            short = short.replace(f"/{name}", "/{collection}")
        assert f" {short}`" in page or f" {short}?" in page, short
