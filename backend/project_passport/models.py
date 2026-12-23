"""Database tables. See docs/DATABASE_SCHEMA.md for the reasoning."""

from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

PROJECT_STATUS = ("planning", "active", "paused", "completed")
TASK_STATUS = ("todo", "in_progress", "done")
PRIORITY = ("low", "medium", "high")
ISSUE_KIND = ("bug", "known_issue")
ISSUE_STATUS = ("open", "in_progress", "resolved")
SEVERITY = ("low", "medium", "high", "critical")
DECISION_STATUS = ("proposed", "accepted", "rejected", "superseded")
MILESTONE_STATUS = ("open", "completed")
NOTE_ORIGIN = ("user", "ai")
SCAN_STATUS = ("completed", "incomplete", "failed")


def utcnow() -> datetime:
    return datetime.now(UTC)


class UTCDateTime(TypeDecorator[datetime]):
    """SQLite drops time zones, so store UTC and restore the zone when reading."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Any) -> datetime | None:
        return value.astimezone(UTC) if value else None

    def process_result_value(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


def one_of(column: str, values: tuple[str, ...]) -> CheckConstraint:
    allowed = ", ".join(f"'{v}'" for v in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=column)


def project_fk() -> Mapped[int]:
    return mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))


class Timestamps:
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, onupdate=utcnow)


class Project(Timestamps, Base):
    __tablename__ = "projects"
    __table_args__ = (one_of("status", PROJECT_STATUS),)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="active")
    current_focus: Mapped[str] = mapped_column(Text, default="")
    archived_at: Mapped[datetime | None] = mapped_column(UTCDateTime, index=True)
    repository: Mapped["Repository | None"] = relationship(
        back_populates="project", cascade="all, delete-orphan", passive_deletes=True
    )


class Repository(Base):
    __tablename__ = "repositories"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), unique=True)
    root_path: Mapped[str] = mapped_column(Text)
    path_key: Mapped[str] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    project: Mapped[Project] = relationship(back_populates="repository")


class Scan(Base):
    __tablename__ = "scans"
    __table_args__ = (one_of("status", SCAN_STATUS), Index(None, "repository_id", "started_at"))
    id: Mapped[int] = mapped_column(primary_key=True)
    repository_id: Mapped[int] = mapped_column(ForeignKey("repositories.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String(20))
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    head_commit: Mapped[str | None] = mapped_column(String(64))
    branch: Mapped[str | None] = mapped_column(Text)
    file_count: Mapped[int] = mapped_column(default=0)
    excluded_count: Mapped[int] = mapped_column(default=0)
    total_bytes: Mapped[int] = mapped_column(default=0)
    snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSON, deferred=True)
    snapshot_version: Mapped[int] = mapped_column(default=1)
    error_code: Mapped[str | None] = mapped_column(String(60))


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (UniqueConstraint("project_id", "kind", "language"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = project_fk()
    kind: Mapped[str] = mapped_column(String(40))
    language: Mapped[str] = mapped_column(String(5))
    content: Mapped[str] = mapped_column(Text)
    generated_hash: Mapped[str] = mapped_column(String(64), default="")
    generation_method: Mapped[str] = mapped_column(String(30), default="deterministic")
    scan_id: Mapped[int | None] = mapped_column(ForeignKey("scans.id", ondelete="SET NULL"))
    generated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class DocumentRevision(Base):
    __tablename__ = "document_revisions"
    __table_args__ = (
        one_of("reason", ("regenerated", "edited")),
        Index(None, "document_id", "created_at"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    content: Mapped[str] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class Milestone(Timestamps, Base):
    __tablename__ = "milestones"
    __table_args__ = (one_of("status", MILESTONE_STATUS), Index(None, "project_id"))
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = project_fk()
    title: Mapped[str] = mapped_column(String(300))
    description: Mapped[str] = mapped_column(Text, default="")
    due_date: Mapped[date | None]
    status: Mapped[str] = mapped_column(String(20), default="open")


class Task(Timestamps, Base):
    __tablename__ = "tasks"
    __table_args__ = (
        one_of("status", TASK_STATUS),
        one_of("priority", PRIORITY),
        Index(None, "project_id", "status"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = project_fk()
    milestone_id: Mapped[int | None] = mapped_column(
        ForeignKey("milestones.id", ondelete="SET NULL"), index=True
    )
    title: Mapped[str] = mapped_column(String(300))
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="todo")
    priority: Mapped[str] = mapped_column(String(10), default="medium")


class Issue(Timestamps, Base):
    __tablename__ = "issues"
    __table_args__ = (
        one_of("kind", ISSUE_KIND),
        one_of("status", ISSUE_STATUS),
        one_of("severity", SEVERITY),
        Index(None, "project_id", "status"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = project_fk()
    kind: Mapped[str] = mapped_column(String(20), default="bug")
    title: Mapped[str] = mapped_column(String(300))
    description: Mapped[str] = mapped_column(Text, default="")
    workaround: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="open")
    severity: Mapped[str] = mapped_column(String(10), default="medium")


class Decision(Timestamps, Base):
    __tablename__ = "decisions"
    __table_args__ = (one_of("status", DECISION_STATUS), Index(None, "project_id", "status"))
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = project_fk()
    title: Mapped[str] = mapped_column(String(300))
    context: Mapped[str] = mapped_column(Text, default="")
    decision: Mapped[str] = mapped_column(Text, default="")
    consequences: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="accepted")
    decided_on: Mapped[date | None]
    superseded_by_id: Mapped[int | None] = mapped_column(ForeignKey("decisions.id", ondelete="SET NULL"))


class Note(Timestamps, Base):
    __tablename__ = "notes"
    __table_args__ = (one_of("origin", NOTE_ORIGIN), Index(None, "project_id"))
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = project_fk()
    title: Mapped[str] = mapped_column(String(300))
    body: Mapped[str] = mapped_column(Text, default="")
    origin: Mapped[str] = mapped_column(String(10), default="user")


class Setting(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    value: Mapped[Any] = mapped_column(JSON)


class HandoverExport(Base):
    __tablename__ = "handover_exports"
    __table_args__ = (one_of("format", ("markdown", "zip")), Index(None, "project_id", "created_at"))
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = project_fk()
    scan_id: Mapped[int | None] = mapped_column(ForeignKey("scans.id", ondelete="SET NULL"))
    format: Mapped[str] = mapped_column(String(10))
    language: Mapped[str] = mapped_column(String(5))
    head_commit: Mapped[str | None] = mapped_column(String(64))
    content_hash: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int]
    redaction_count: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
