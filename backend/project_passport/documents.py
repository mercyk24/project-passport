"""Builds Markdown from a stored snapshot and recorded knowledge, without AI."""

import hashlib
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from .errors import AppError
from .models import Decision, Issue, Milestone, Note, Project, Scan, Task, utcnow
from .texts import text

BEGIN, END = "<!-- passport:begin generated -->", "<!-- passport:end generated -->"
_LEVEL = {"critical": 0, "high": 1, "medium": 2, "low": 3}


@dataclass
class Context:
    project: Project
    language: str
    scan: Scan | None = None
    snapshot: dict[str, Any] = field(default_factory=dict)
    current_head: str | None = None
    tasks: list[Task] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)
    decisions: list[Decision] = field(default_factory=list)
    milestones: list[Milestone] = field(default_factory=list)
    notes: list[Note] = field(default_factory=list)
    now: datetime = field(default_factory=utcnow)

    def t(self, key: str, **params: Any) -> str:
        return text(self.language, key, **params)

    @property
    def stale(self) -> bool:
        return bool(self.scan and self.current_head and self.current_head != self.scan.head_commit)


Lines = list[str]


def plain(value: Any) -> str:
    """One line of text that cannot add Markdown structure, links or HTML."""
    line = " ".join(str(value).split())
    line = line.replace("&", "&amp;").replace("<", "&lt;").replace("`", "'")
    return re.sub(r"([\\\[\]*|])", r"\\\1", line)


def code(value: Any) -> str:
    return "`" + " ".join(str(value).split()).replace("`", "'").replace("<!--", "< !--") + "`"


def quote(value: str) -> Lines:
    """Multi-line text a person wrote. It keeps its Markdown but stays inside a block quote."""
    safe = value.strip().replace("<!--", "&lt;!--")
    return ["", *(f"> {line}".rstrip() for line in safe.splitlines()), ""]


def fact(c: Context, item: dict[str, Any]) -> str:
    sources = item.get("sources") or [item["source"]]
    return f"{c.t('label.' + item['confidence'])}: " + ", ".join(code(s) for s in sources[:3])


def section(title: str, body: Lines, empty: str) -> Lines:
    return [f"## {title}", "", *(body or [empty]), ""]


# --- sections ---------------------------------------------------------------------------------


def overview(c: Context) -> Lines:
    p = c.project
    recorded = c.t("label.recorded")
    lines = [
        f"- **{c.t('f.name')}:** {plain(p.name)} ({recorded})",
        f"- **{c.t('f.status')}:** {c.t('v.' + p.status)} ({recorded})",
    ]
    if p.description.strip():
        lines += [f"- **{c.t('f.description')}** ({recorded}):", *quote(p.description)]
    for item in c.snapshot.get("metadata", [])[:8]:
        details = [plain(item["name"] or "?")]
        details += [plain(item["description"])] if item.get("description") else []
        details += [f"{c.t('f.version')} {plain(item['version'])}"] if item.get("version") else []
        details += [f"{c.t('f.license')} {plain(item['license'])}"] if item.get("license") else []
        lines.append(
            f"- **{c.t('f.package')}:** {'; '.join(details)} ({c.t('label.verified')}: {code(item['source'])})"
        )
    readme = c.snapshot.get("readme")
    if readme and readme.get("excerpt"):
        lines += ["", f"{c.t('readme.says')} ({c.t('label.verified')}: {code(readme['path'])})"]
        lines += ["", f"> {plain(readme['excerpt'])}"]
    return section(c.t("h.overview"), lines, c.t("none"))


def focus(c: Context) -> Lines:
    value = c.project.current_focus.strip()
    return section(f"{c.t('h.focus')} ({c.t('label.recorded')})", quote(value) if value else [], c.t("none"))


def _stack(c: Context, title: str, categories: set[str] | None) -> Lines:
    lines = [
        f"- **{plain(s['name'])}** ({fact(c, s)})"
        for s in c.snapshot.get("stack", [])
        if categories is None or s["category"] in categories
    ]
    return section(c.t(title), lines, c.t("none.detected"))


def stack(c: Context) -> Lines:
    return _stack(c, "h.stack", None)


def languages(c: Context) -> Lines:
    lines = [
        f"- {plain(x['name'])}: {x['percent']}% ({c.t('f.files', count=x['files'])})"
        for x in c.snapshot.get("languages", [])[:12]
    ]
    return section(f"{c.t('h.languages')} ({c.t('label.inferred')})", lines, c.t("none.detected"))


def runtimes(c: Context) -> Lines:
    lines = [
        f"- {plain(r['name'])} {code(r['version'])} ({fact(c, r)})" for r in c.snapshot.get("runtimes", [])
    ]
    return section(c.t("h.runtimes"), lines, c.t("none.detected"))


def directories(c: Context) -> Lines:
    lines = []
    for x in c.snapshot.get("directories", [])[:20]:
        role = f": {c.t('role.' + x['role'])} ({c.t('label.inferred')})" if x.get("role") else ""
        lines.append(f"- {code(x['path'] + '/')}{role}, {c.t('f.files', count=x['files'])}")
    return section(c.t("h.directories"), lines, c.t("none.detected"))


def components(c: Context) -> Lines:
    """A folder with its own manifest is a component. How components interact is not known."""
    by_folder: dict[str, list[str]] = {}
    for s in c.snapshot.get("stack", []):
        if s["category"] in ("framework", "database"):
            for source in s["sources"]:
                by_folder.setdefault(source.rpartition("/")[0] or ".", []).append(s["name"])
    lines = [
        f"- {code(folder)}: {', '.join(plain(n) for n in dict.fromkeys(names))} ({c.t('label.inferred')})"
        for folder, names in sorted(by_folder.items())
    ]
    return section(c.t("h.components"), lines, c.t("none.detected"))


def _commands(c: Context, title: str, keep: Callable[[dict[str, Any]], bool]) -> Lines:
    lines = []
    for x in [x for x in c.snapshot.get("commands", []) if keep(x)][:40]:
        detail = f": {code(x['detail'])}" if x.get("detail") else ""
        where = "" if x["folder"] == "." else " " + c.t("f.in_folder", folder=x["folder"].replace("`", "'"))
        lines.append(f"- {code(x['command'])}{where}{detail} ({fact(c, x)})")
    return section(c.t(title), lines, c.t("none.detected"))


def setup(c: Context) -> Lines:
    return _commands(c, "h.setup", lambda x: x["purpose"] == "install")


def scripts(c: Context) -> Lines:
    return _commands(c, "h.scripts", lambda x: x["purpose"] == "script")


def commands(c: Context) -> Lines:
    return _commands(c, "h.commands", lambda x: True)


def test_commands(c: Context) -> Lines:
    return _commands(
        c,
        "h.test_commands",
        lambda x: bool(re.search(r"\b(test|tests|e2e|coverage)\b", x["command"].replace(":", " "))),
    )


def test_tools(c: Context) -> Lines:
    return _stack(c, "h.test_tools", {"testing"})


def tests(c: Context) -> Lines:
    lines = [f"- {code(x['path'])} ({c.t('label.inferred')})" for x in c.snapshot.get("tests", [])]
    return section(c.t("h.tests"), lines, c.t("none.detected"))


def deployment(c: Context) -> Lines:
    return _stack(c, "h.deployment", {"deployment", "ci"})


def existing_documents(c: Context) -> Lines:
    lines = [f"- {code(p)}" for p in c.snapshot.get("documents", [])[:30]]
    return section(f"{c.t('h.documents')} ({c.t('label.verified')})", lines, c.t("none.detected"))


def warnings(c: Context) -> Lines:
    found = c.snapshot.get("warnings", [])
    if not found:
        return []
    return section(
        c.t("h.warnings"),
        [f"- {c.t('w.' + w['code'], path=w['path'].replace('`', chr(39)))}" for w in found[:20]],
        "",
    )


def progress(c: Context) -> Lines:
    done = sum(x.status == "done" for x in c.tasks)
    active = sum(x.status == "in_progress" for x in c.tasks)
    lines = [
        "- " + c.t("progress.tasks", done=done, total=len(c.tasks), active=active),
        "- " + c.t("progress.issues", count=sum(i.status != "resolved" for i in c.issues)),
    ]
    return section(f"{c.t('h.progress')} ({c.t('label.recorded')})", lines, "")


def _by_priority(items: Iterable[Any]) -> list[Any]:
    return sorted(
        items,
        key=lambda x: (x.status != "in_progress", _LEVEL[getattr(x, "priority", None) or x.severity], x.id),
    )


def pending_tasks(c: Context) -> list[Task]:
    return _by_priority(x for x in c.tasks if x.status != "done")


def open_issues(c: Context) -> list[Issue]:
    return _by_priority(x for x in c.issues if x.status != "resolved")


def _task_lines(c: Context, items: Iterable[Task]) -> Lines:
    titles = {m.id: m.title for m in c.milestones}
    lines: Lines = []
    for x in items:
        details = [c.t("v." + x.status), c.t("v." + x.priority)]
        details += [plain(titles[x.milestone_id])] if x.milestone_id in titles else []
        lines.append(f"- **{plain(x.title)}** ({', '.join(details)})")
        if x.description.strip():
            lines += quote(x.description)
    return lines


def tasks(c: Context) -> Lines:
    return section(
        f"{c.t('h.tasks')} ({c.t('label.recorded')})", _task_lines(c, pending_tasks(c)), c.t("none")
    )


def done_tasks(c: Context) -> Lines:
    items = [x for x in c.tasks if x.status == "done"]
    return section(f"{c.t('h.done')} ({c.t('label.recorded')})", _task_lines(c, items), c.t("none"))


def issues(c: Context) -> Lines:
    lines: Lines = []
    for x in open_issues(c):
        details = ", ".join(c.t("v." + v) for v in (x.kind, x.status, x.severity))
        lines.append(f"- **{plain(x.title)}** ({details})")
        if x.description.strip():
            lines += quote(x.description)
        if x.workaround.strip():
            lines += [f"  {c.t('f.workaround')}:", *quote(x.workaround)]
    return section(f"{c.t('h.issues')} ({c.t('label.recorded')})", lines, c.t("none"))


def decisions(c: Context) -> Lines:
    lines: Lines = []
    for x in c.decisions:
        when = f", {x.decided_on.isoformat()}" if x.decided_on else ""
        lines += [f"### {plain(x.title)} ({c.t('v.' + x.status)}{when})", ""]
        for name in ("context", "decision", "consequences"):
            if value := getattr(x, name).strip():
                lines += [f"**{c.t('f.' + name)}:**", *quote(value)]
    return section(f"{c.t('h.decisions')} ({c.t('label.recorded')})", lines, c.t("none"))


def milestones(c: Context) -> Lines:
    lines: Lines = []
    for x in sorted(
        c.milestones, key=lambda m: (m.status == "completed", m.due_date is None, m.due_date or 0, m.id)
    ):
        mine = [task for task in c.tasks if task.milestone_id == x.id]
        details = [c.t("v." + x.status)]
        details += [c.t("f.due", date=x.due_date.isoformat())] if x.due_date else []
        details += [f"{sum(task.status == 'done' for task in mine)}/{len(mine)}"] if mine else []
        lines.append(f"- **{plain(x.title)}** ({', '.join(details)})")
        if x.description.strip():
            lines += quote(x.description)
    return section(f"{c.t('h.milestones')} ({c.t('label.recorded')})", lines, c.t("none"))


def notes(c: Context) -> Lines:
    lines: Lines = []
    for x in c.notes:
        label = c.t("label.ai" if x.origin == "ai" else "label.recorded")
        lines += [f"### {plain(x.title)} ({label})", *quote(x.body)]
    return section(c.t("h.notes"), lines, c.t("none"))


def activity(c: Context) -> Lines:
    found = c.snapshot.get("activity")
    lines: Lines = []
    if found and found["commits"]:
        lines = [
            c.t(
                "activity.summary",
                commits=found["commits"],
                people=found["contributor_count"],
                date=found["last_commit"][:10],
            )
        ]
        lines += [c.t("activity.limited", commits=found["commits"])] if found["limited"] else []
        lines += ["", *(_commit_line(x) for x in found["recent"][:15])]
    return section(f"{c.t('h.activity')} ({c.t('label.verified')}: Git)", lines, c.t("none.detected"))


def _commit_line(commit: dict[str, Any]) -> str:
    return f"- {commit['date'][:10]} {code(commit['sha'][:8])} {plain(commit['subject'])}"


def changelog(c: Context) -> Lines:
    recent = c.snapshot.get("activity", {}).get("recent", [])
    if not recent:
        return [c.t("none.detected"), ""]
    lines = [c.t("changelog.basis", count=len(recent))]
    heading: str | None = c.t("h.unreleased")
    for commit in recent:
        if commit["tags"]:
            heading = ", ".join(plain(tag) for tag in commit["tags"])
        if commit["merge"]:
            continue
        if heading:
            lines += ["", f"## {heading}", ""]
            heading = None
        lines.append(_commit_line(commit))
    return [*lines, ""]


def next_actions(c: Context) -> list[dict[str, str]]:
    """Rule: work in progress, then serious issues, then tasks by priority, then other issues."""
    pending, open_ = pending_tasks(c), open_issues(c)
    active = [x for x in pending if x.status == "in_progress"]
    serious = [x for x in open_ if x.severity in ("critical", "high")]
    ordered = [
        *(("continue_task", x) for x in active),
        *(("fix_issue", x) for x in serious),
        *(("start_task", x) for x in pending if x not in active),
        *(("fix_issue", x) for x in open_ if x not in serious),
    ]
    return [{"action": action, "title": x.title} for action, x in ordered[:10]]


def next_steps(c: Context) -> Lines:
    items = next_actions(c)
    lines = [f"{i}. {c.t('next.' + x['action'], title=plain(x['title']))}" for i, x in enumerate(items, 1)]
    return section(c.t("h.next"), [c.t("next.basis"), "", *lines] if lines else [], c.t("next.none"))


def unknown(key: str) -> Callable[[Context], Lines]:
    return lambda c: section(c.t("h.open_questions"), [c.t(key)], "")


HANDOVER_SECTIONS = (
    overview, focus, next_steps, progress, tasks, issues, decisions, milestones, stack, runtimes, languages,
    directories, components, commands, tests, existing_documents, activity, notes, warnings,
)  # fmt: skip
KINDS: dict[str, tuple[Callable[[Context], Lines], ...]] = {
    "PROJECT_OVERVIEW": (overview, focus, progress, stack, languages, directories, existing_documents),
    "ARCHITECTURE": (components, stack, directories, deployment, decisions, unknown("unknown.architecture")),
    "REQUIREMENTS": (milestones, tasks, unknown("unknown.requirements")),
    "DEVELOPMENT_GUIDE": (runtimes, setup, scripts, directories, deployment, warnings),
    "TESTING": (test_tools, test_commands, tests, unknown("unknown.coverage")),
    "ROADMAP": (milestones, tasks, issues, done_tasks),
    "CHANGELOG": (changelog,),
    "SESSION_HANDOVER": HANDOVER_SECTIONS,
}


def header(c: Context) -> Lines:
    lines = [c.t("meta.generated", date=c.now.date().isoformat())]
    if c.scan is None:
        lines.append(c.t("meta.no_scan"))
    else:
        day = c.scan.started_at.date().isoformat()
        if c.scan.head_commit:
            branch = plain(c.scan.branch or "detached HEAD")
            lines.append(c.t("meta.source", commit=c.scan.head_commit[:12], branch=branch, date=day))
        else:
            lines.append(c.t("meta.no_commit", date=day))
        if c.stale and c.current_head:
            lines.append(f"**{c.t('meta.stale', commit=c.current_head[:12])}**")
        if c.scan.status == "incomplete":
            lines.append(f"**{c.t('meta.incomplete')}**")
        lines.append(c.t("meta.uncommitted"))
    lines += [c.t("meta.legend"), c.t("meta.untrusted")]
    return [line for text_line in lines for line in (text_line, "")]


def body(c: Context, sections: Iterable[Callable[[Context], Lines]]) -> str:
    lines = header(c)
    for build in sections:
        lines += build(c)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def digest(value: str) -> str:
    return hashlib.sha256(value.strip().encode()).hexdigest()


def split_generated(content: str) -> tuple[str, str, str] | None:
    """Text before, inside and after the markers, or None if they are missing or damaged."""
    if content.count(BEGIN) != 1 or content.count(END) != 1 or content.index(BEGIN) > content.index(END):
        return None
    before, rest = content.split(BEGIN)
    inside, after = rest.split(END)
    return before, inside, after


def merge(
    existing: str | None, generated_hash: str, new: str, c: Context, kind: str, replace_edits: bool
) -> str:
    """Put generated text between the markers and keep everything the user wrote around it."""
    block = f"{BEGIN}\n{new}\n{END}"
    if existing is None:
        return (
            f"# {c.t('doc.' + kind)}: {plain(c.project.name)}\n\n{block}\n\n"
            f"## {c.t('notes.heading')}\n\n{c.t('notes.hint')}\n"
        )
    parts = split_generated(existing)
    edited = parts is None or digest(parts[1]) != generated_hash
    if edited and not replace_edits:
        raise AppError("document_has_edits", 409)
    if parts is None:
        kept = existing.replace(BEGIN, "").replace(END, "").strip()
        return f"{block}\n\n{kept}\n"
    return f"{parts[0]}{block}{parts[2]}"
