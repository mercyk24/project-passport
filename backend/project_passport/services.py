"""Work that combines the database with repository reads."""

import json
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import activity, documents
from .config import Config
from .documents import Context
from .errors import AppError, not_found
from .git_reader import GitReader
from .models import (
    Decision,
    Document,
    DocumentRevision,
    Issue,
    Milestone,
    Note,
    Project,
    Repository,
    Scan,
    Setting,
    Task,
    utcnow,
)
from .paths import find_repository, path_key
from .scanner import scan
from .schemas import SettingsOut

KEEP_SCANS = 20
KEEP_REVISIONS = 20
RECENT_COMMITS = 100


def get_project(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise not_found("project")
    return project


def link_repository(db: Session, project: Project, raw_path: str, config: Config) -> None:
    root = find_repository(raw_path, config)
    key = path_key(root)
    if db.scalar(select(Repository).where(Repository.path_key == key, Repository.project_id != project.id)):
        raise AppError("repo_already_added", 409)
    GitReader(root, config.git_seconds).verify()
    if project.repository and project.repository.path_key == key:
        return
    if project.repository:  # scans of another folder no longer describe this project
        db.delete(project.repository)
        project.repository = None
        db.flush()
    project.repository = Repository(root_path=str(root), path_key=key)


def repository_root(project: Project, config: Config) -> Path:
    """The stored root, checked again because folders and rules can change."""
    if project.repository is None:
        raise AppError("repo_not_linked", 409)
    root = Path(project.repository.root_path)
    if not (root / ".git").exists():
        raise AppError("repo_missing", 409)
    if path_key(find_repository(str(root), config)) != project.repository.path_key:
        raise AppError("repo_missing", 409)
    return root


def git_for(project: Project, config: Config) -> GitReader:
    return GitReader(repository_root(project, config), config.git_seconds)


def run_scan(db: Session, project: Project, config: Config) -> Scan:
    root = repository_root(project, config)
    assert project.repository is not None  # noqa: S101 - checked by repository_root
    row = Scan(repository_id=project.repository.id, started_at=utcnow(), status="failed")
    try:
        result = scan(root, config)
        git = GitReader(root, config.git_seconds)
        recent, _ = activity.commits(git, limit=RECENT_COMMITS)
        result.snapshot["activity"] = {**activity.summary(git), "recent": recent}
    except AppError as exc:
        row.error_code, row.finished_at = exc.code, utcnow()
        db.add(row)
        db.commit()
        raise
    row.status = "completed" if result.complete else "incomplete"
    row.head_commit, row.branch = result.head, result.branch
    row.file_count, row.excluded_count = result.file_count, result.excluded_count
    row.total_bytes, row.snapshot = result.total_bytes, result.snapshot
    row.finished_at = utcnow()
    db.add(row)
    db.flush()
    keep = (
        select(Scan.id)
        .where(Scan.repository_id == row.repository_id)
        .order_by(Scan.id.desc())
        .limit(KEEP_SCANS)
    )
    in_use = select(Document.scan_id).where(Document.scan_id.is_not(None))
    db.execute(
        delete(Scan)
        .where(Scan.repository_id == row.repository_id, Scan.id.not_in(keep), Scan.id.not_in(in_use))
        .execution_options(synchronize_session=False)
    )
    db.commit()
    return row


def latest_scan(db: Session, project: Project) -> Scan | None:
    if project.repository is None:
        return None
    return db.scalar(
        select(Scan)
        .where(Scan.repository_id == project.repository.id, Scan.status != "failed")
        .order_by(Scan.id.desc())
        .limit(1)
    )


def snapshot_of(scan_row: Scan | None) -> dict[str, Any]:
    if scan_row is None:
        return {}
    if not isinstance(scan_row.snapshot, dict) or "files" not in scan_row.snapshot:
        raise AppError("scan_damaged", 409)
    return scan_row.snapshot


def current_head(project: Project, config: Config) -> tuple[str | None, str | None]:
    """The live commit and, if it cannot be read, why. Never raises."""
    try:
        return git_for(project, config).head(), None
    except AppError as exc:
        return None, exc.code


def build_context(db: Session, project: Project, language: str, config: Config) -> Context:
    row = latest_scan(db, project)

    def rows(model: Any) -> list[Any]:
        return list(db.scalars(select(model).where(model.project_id == project.id).order_by(model.id)))

    return Context(
        project=project,
        language=language,
        scan=row,
        snapshot=snapshot_of(row),
        current_head=current_head(project, config)[0] if row else None,
        tasks=rows(Task),
        issues=rows(Issue),
        decisions=rows(Decision),
        milestones=rows(Milestone),
        notes=rows(Note),
    )


def find_document(db: Session, project_id: int, kind: str, language: str) -> Document | None:
    return db.scalar(
        select(Document).where(
            Document.project_id == project_id, Document.kind == kind, Document.language == language
        )
    )


def _keep_revision(db: Session, row: Document, reason: str) -> None:
    db.add(DocumentRevision(document_id=row.id, content=row.content, reason=reason))
    db.flush()
    keep = (
        select(DocumentRevision.id)
        .where(DocumentRevision.document_id == row.id)
        .order_by(DocumentRevision.id.desc())
        .limit(KEEP_REVISIONS)
    )
    db.execute(
        delete(DocumentRevision)
        .where(DocumentRevision.document_id == row.id, DocumentRevision.id.not_in(keep))
        .execution_options(synchronize_session=False)
    )


def generate_document(
    db: Session, project: Project, kind: str, language: str, replace_edits: bool, config: Config
) -> Document:
    context = build_context(db, project, language, config)
    new = documents.body(context, documents.KINDS[kind])
    row = find_document(db, project.id, kind, language)
    content = documents.merge(
        row.content if row else None, row.generated_hash if row else "", new, context, kind, replace_edits
    )
    if row is None:
        row = Document(project_id=project.id, kind=kind, language=language, content=content)
        db.add(row)
    else:
        _keep_revision(db, row, "regenerated")
        row.content = content
    row.generated_hash = documents.digest(new)
    row.scan_id = context.scan.id if context.scan else None
    row.generated_at = row.updated_at = utcnow()
    db.commit()
    return row


def save_document(db: Session, row: Document, content: str) -> None:
    content = content.replace("\r\n", "\n")
    if content != row.content:
        _keep_revision(db, row, "edited")
        row.content, row.updated_at = content, utcnow()
    db.commit()


def saved_documents(db: Session, project_id: int, language: str) -> dict[str, str]:
    found = db.scalars(
        select(Document).where(Document.project_id == project_id, Document.language == language)
    )
    return {row.kind: row.content for row in found}


def load_settings(db: Session) -> SettingsOut:
    stored = {row.key: row.value for row in db.scalars(select(Setting))}
    valid = {}
    for key, value in stored.items():
        try:  # one damaged value must not take the others with it
            SettingsOut.model_validate({key: value})
            valid[key] = value
        except ValueError:
            continue
    return SettingsOut.model_validate(valid)


def save_settings(db: Session, changes: dict[str, Any]) -> SettingsOut:
    for key, value in changes.items():
        db.merge(Setting(key=key, value=json.loads(json.dumps(value))))
    db.commit()
    return load_settings(db)
