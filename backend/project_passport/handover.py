"""Assembles the portable context package."""

import io
import json
import zipfile
from dataclasses import dataclass
from typing import Any

from . import documents as doc
from .documents import Context
from .secrets import redact, redact_value

FORMAT_VERSION = 1


def zip_files(files: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content.encode("utf-8"))
    return buffer.getvalue()


@dataclass
class Package:
    markdown: str
    context: dict[str, Any]
    files: dict[str, str]
    redactions: int

    def zip_bytes(self) -> bytes:
        return zip_files(self.files)


def _row(item: Any, *names: str) -> dict[str, Any]:
    values = {name: getattr(item, name) for name in names}
    return {k: v.isoformat() if hasattr(v, "isoformat") else v for k, v in values.items()}


def machine_context(c: Context, include_notes: bool, include_activity: bool) -> dict[str, Any]:
    snap, scan = c.snapshot, c.scan
    result: dict[str, Any] = {
        "format": "project-passport-context",
        "format_version": FORMAT_VERSION,
        "generated_at": c.now.isoformat(),
        "generation_method": "deterministic",
        "language": c.language,
        "notice": c.t("meta.untrusted"),
        "project": _row(c.project, "name", "description", "status", "current_focus"),
        "source": scan
        and {
            "commit": scan.head_commit,
            "branch": scan.branch,
            "scanned_at": scan.started_at.isoformat(),
            "complete": scan.status == "completed",
            "stale": c.stale,
            "current_commit": c.current_head,
        },
        "metadata": snap.get("metadata", []),
        "readme": snap.get("readme"),
        "stack": snap.get("stack", []),
        "runtimes": snap.get("runtimes", []),
        "languages": snap.get("languages", []),
        "directories": snap.get("directories", []),
        "commands": snap.get("commands", []),
        "tests": snap.get("tests", []),
        "documents": snap.get("documents", []),
        "progress": {
            "tasks_total": len(c.tasks),
            "tasks_done": sum(x.status == "done" for x in c.tasks),
            "issues_open": len(doc.open_issues(c)),
        },
        "tasks": [_row(x, "title", "description", "status", "priority") for x in doc.pending_tasks(c)],
        "issues": [
            _row(x, "kind", "title", "description", "workaround", "status", "severity")
            for x in doc.open_issues(c)
        ],
        "decisions": [
            _row(x, "title", "context", "decision", "consequences", "status", "decided_on")
            for x in c.decisions
        ],
        "milestones": [_row(x, "title", "description", "status", "due_date") for x in c.milestones],
        "next_actions": doc.next_actions(c),
    }
    if include_notes:
        result["notes"] = [_row(x, "title", "body", "origin") for x in c.notes]
    if include_activity:
        result["activity"] = snap.get("activity")
    return result


def build(
    c: Context, saved: dict[str, str], include_notes: bool = True, include_activity: bool = True
) -> Package:
    skipped = {fn for fn, keep in ((doc.notes, include_notes), (doc.activity, include_activity)) if not keep}
    sections = [s for s in doc.HANDOVER_SECTIONS if s not in skipped]
    raw = f"# {c.t('doc.HANDOVER')}: {doc.plain(c.project.name)}\n\n{doc.body(c, sections)}\n"
    markdown, redactions = redact(raw)
    context = redact_value(machine_context(c, include_notes, include_activity))
    files = {
        "HANDOVER.md": markdown,
        "context.json": json.dumps(context, ensure_ascii=False, indent=2) + "\n",
        "HOW_TO_USE.md": f"# {c.t('how.title')}\n\n{c.t('how.body')}\n",
    }
    for kind, content in sorted(saved.items()):
        cleaned, count = redact(content)
        redactions += count
        files[f"documents/{kind}.md"] = cleaned
    return Package(markdown, context, files, redactions)
