"""Commits, contributors, branches and change statistics."""

import re
from collections import Counter, defaultdict
from datetime import UTC, date, datetime, timedelta
from typing import Any

from .errors import AppError
from .git_reader import GitReader
from .secrets import is_sensitive_path, redact

MAX_COMMITS = 20_000
STAT_COMMITS = 500
WEEKS = 52
_RECORD = re.compile(rb"\x1e(?=[0-9a-f]{40,64}\x1f)")
_COMMIT_FORMAT = "--format=%x1e%H%x1f%at%x1f%aN%x1f%P%x1f%D%x1f%s"


def _iso(timestamp: str) -> str:
    try:
        return datetime.fromtimestamp(int(timestamp), UTC).isoformat()
    except (ValueError, OverflowError, OSError):
        return datetime.fromtimestamp(0, UTC).isoformat()  # corrupted commit date


def _changes(block: bytes) -> list[tuple[str, int, int]]:
    """Parse `--numstat -z --no-renames`: added TAB deleted TAB path NUL."""
    changes = []
    for line in block.split(b"\0"):
        parts = line.lstrip(b"\n").split(b"\t", 2)
        if len(parts) == 3 and (path := parts[2].decode("utf-8", "replace")) and not is_sensitive_path(path):
            added, deleted = (int(p) if p.isdigit() else 0 for p in parts[:2])  # "-" means binary
            changes.append((path, added, deleted))
    return changes


def _parse(output: bytes) -> list[dict[str, Any]]:
    commits = []
    for record in _RECORD.split(output)[1:]:
        header, _, stats = record.partition(b"\0")
        fields = header.decode("utf-8", "replace").split("\x1f", 5)
        if len(fields) != 6:
            continue
        sha, when, author, parents, refs, subject = fields
        changes = _changes(stats)
        commits.append(
            {
                "sha": sha,
                "date": _iso(when),
                "author": author,
                "subject": redact(subject)[0],
                "merge": " " in parents,
                "tags": [r.removeprefix("tag: ") for r in refs.split(", ") if r.startswith("tag: ")],
                "files": len(changes),
                "added": sum(c[1] for c in changes),
                "deleted": sum(c[2] for c in changes),
                "changes": changes,
            }
        )
    return commits


def branches(git: GitReader) -> list[dict[str, Any]]:
    output = git.run(
        "for-each-ref",
        "--sort=-committerdate",
        "--count=500",
        "--format=%(refname)%1f%(objectname)%1f%(committerdate:unix)",
        "refs/heads",
    )
    current = git.branch()
    result = []
    for line in output.decode("utf-8", "replace").splitlines():
        ref, sha, when = line.split("\x1f")
        name = ref.removeprefix("refs/heads/")
        result.append({"name": name, "sha": sha, "date": _iso(when), "current": name == current})
    return result


def _revision(git: GitReader, branch: str | None) -> str | None:
    """Turn a branch name into a full ref, accepting only names Git itself listed."""
    if branch is None:
        return git.head()
    if branch not in {b["name"] for b in branches(git)}:
        raise AppError("branch_not_found", 404)
    return f"refs/heads/{branch}"


def commits(
    git: GitReader, limit: int = 50, offset: int = 0, branch: str | None = None
) -> tuple[list[dict[str, Any]], int]:
    revision = _revision(git, branch)
    if revision is None:
        return [], 0
    total = int(git.run("rev-list", "--count", revision, "--"))
    output = git.log(
        "-z", "--numstat", f"--max-count={limit}", f"--skip={offset}", _COMMIT_FORMAT, revision, "--"
    )
    items = _parse(output)
    for item in items:
        del item["changes"]
    return items, total


def summary(git: GitReader, today: date | None = None) -> dict[str, Any]:
    head = git.head()
    empty: dict[str, Any] = {
        "commits": 0,
        "limited": False,
        "first_commit": None,
        "last_commit": None,
        "weeks": [],
        "contributors": [],
        "contributor_count": 0,
        "changed_files": [],
        "changed_files_commits": 0,
    }
    if head is None:
        return empty
    output = git.log("-z", f"--max-count={MAX_COMMITS + 1}", "--format=%at%x1f%aE%x1f%aN", head, "--")
    rows = [r.split("\x1f", 2) for r in output.decode("utf-8", "replace").split("\0") if r.count("\x1f") >= 2]
    limited, rows = len(rows) > MAX_COMMITS, rows[:MAX_COMMITS]

    # Emails tell apart people who share a name. They are never returned.
    people: dict[str, dict[str, Any]] = defaultdict(lambda: {"commits": 0, "names": Counter(), "last": 0})
    today = today or datetime.now(UTC).date()
    this_week = today - timedelta(days=today.weekday())
    per_week: Counter[date] = Counter()
    times = []
    for when, email, name in rows:
        timestamp = int(when) if when.lstrip("-").isdigit() else 0
        times.append(timestamp)
        person = people[email.strip().lower() or name]
        person["commits"] += 1
        person["names"][name] += 1
        person["last"] = max(person["last"], timestamp)
        day = date.fromisoformat(_iso(when)[:10])
        per_week[day - timedelta(days=day.weekday())] += 1

    recent = _parse(git.log("-z", "--numstat", f"--max-count={STAT_COMMITS}", _COMMIT_FORMAT, head, "--"))
    files: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    for commit in recent:
        for path, added, deleted in commit["changes"]:
            entry = files[path]
            entry[0] += 1
            entry[1] += added
            entry[2] += deleted

    ranked = sorted(people.values(), key=lambda p: -p["commits"])
    weeks = [this_week - timedelta(weeks=i) for i in reversed(range(WEEKS))]
    return {
        "commits": len(rows),
        "limited": limited,
        "first_commit": _iso(str(min(times))) if times else None,
        "last_commit": _iso(str(max(times))) if times else None,
        "weeks": [{"week": w.isoformat(), "commits": per_week[w]} for w in weeks],
        "contributors": [
            {
                "name": p["names"].most_common(1)[0][0],
                "commits": p["commits"],
                "last_commit": _iso(str(p["last"])),
            }
            for p in ranked[:50]
        ],
        "contributor_count": len(people),
        "changed_files": [
            {"path": p, "commits": c, "added": a, "deleted": x}
            for p, (c, a, x) in sorted(
                files.items(), key=lambda kv: (-kv[1][0], -kv[1][1] - kv[1][2], kv[0])
            )[:20]
        ],
        "changed_files_commits": len(recent),
    }
