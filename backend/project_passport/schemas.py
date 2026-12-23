"""Request and response shapes."""

from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from . import models as m
from .texts import Language

RecordId = Annotated[int, Field(ge=1, le=2**63 - 1)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Body = Annotated[str, StringConstraints(max_length=50_000)]


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Patch(In):
    """Every field is optional, but only fields listed in _nullable may be set to null."""

    _nullable: frozenset[str] = frozenset()

    @model_validator(mode="after")
    def _no_unexpected_null(self) -> "Patch":
        for name in self.model_fields_set:
            if getattr(self, name) is None and name not in self._nullable:
                raise ValueError(f"{name} cannot be null")
        return self


class RepositoryOut(Out):
    root_path: str
    created_at: datetime


class ProjectIn(In):
    name: Name
    description: Body = ""
    status: Literal[*m.PROJECT_STATUS] = "active"
    current_focus: Body = ""
    repository_path: Annotated[str, StringConstraints(max_length=4096)] | None = None


class ProjectPatch(Patch):
    name: Name | None = None
    description: Body | None = None
    status: Literal[*m.PROJECT_STATUS] | None = None
    current_focus: Body | None = None


class ProjectOut(Out):
    id: int
    name: str
    description: str
    status: str
    current_focus: str
    archived_at: datetime | None
    created_at: datetime
    updated_at: datetime
    repository: RepositoryOut | None


class RepositoryIn(In):
    path: Annotated[str, StringConstraints(max_length=4096)]


class ScanOut(Out):
    id: int
    status: str
    started_at: datetime
    finished_at: datetime | None
    head_commit: str | None
    branch: str | None
    file_count: int
    excluded_count: int
    total_bytes: int
    error_code: str | None


class MilestoneIn(In):
    title: Title
    description: Body = ""
    due_date: date | None = None
    status: Literal[*m.MILESTONE_STATUS] = "open"


class MilestonePatch(Patch):
    _nullable = frozenset({"due_date"})
    title: Title | None = None
    description: Body | None = None
    due_date: date | None = None
    status: Literal[*m.MILESTONE_STATUS] | None = None


class TaskIn(In):
    title: Title
    description: Body = ""
    status: Literal[*m.TASK_STATUS] = "todo"
    priority: Literal[*m.PRIORITY] = "medium"
    milestone_id: RecordId | None = None


class TaskPatch(Patch):
    _nullable = frozenset({"milestone_id"})
    title: Title | None = None
    description: Body | None = None
    status: Literal[*m.TASK_STATUS] | None = None
    priority: Literal[*m.PRIORITY] | None = None
    milestone_id: RecordId | None = None


class IssueIn(In):
    title: Title
    kind: Literal[*m.ISSUE_KIND] = "bug"
    description: Body = ""
    workaround: Body = ""
    status: Literal[*m.ISSUE_STATUS] = "open"
    severity: Literal[*m.SEVERITY] = "medium"


class IssuePatch(Patch):
    title: Title | None = None
    kind: Literal[*m.ISSUE_KIND] | None = None
    description: Body | None = None
    workaround: Body | None = None
    status: Literal[*m.ISSUE_STATUS] | None = None
    severity: Literal[*m.SEVERITY] | None = None


class DecisionIn(In):
    title: Title
    context: Body = ""
    decision: Body = ""
    consequences: Body = ""
    status: Literal[*m.DECISION_STATUS] = "accepted"
    decided_on: date | None = None
    superseded_by_id: RecordId | None = None


class DecisionPatch(Patch):
    _nullable = frozenset({"decided_on", "superseded_by_id"})
    title: Title | None = None
    context: Body | None = None
    decision: Body | None = None
    consequences: Body | None = None
    status: Literal[*m.DECISION_STATUS] | None = None
    decided_on: date | None = None
    superseded_by_id: RecordId | None = None


class NoteIn(In):
    title: Title
    body: Body = ""
    origin: Literal[*m.NOTE_ORIGIN] = "user"


class NotePatch(Patch):
    title: Title | None = None
    body: Body | None = None


class ItemOut(Out):
    id: int
    created_at: datetime
    updated_at: datetime


class MilestoneOut(ItemOut, MilestoneIn):
    model_config = ConfigDict(from_attributes=True, extra="ignore")


class TaskOut(ItemOut, TaskIn):
    model_config = ConfigDict(from_attributes=True, extra="ignore")


class IssueOut(ItemOut, IssueIn):
    model_config = ConfigDict(from_attributes=True, extra="ignore")


class DecisionOut(ItemOut, DecisionIn):
    model_config = ConfigDict(from_attributes=True, extra="ignore")


class NoteOut(ItemOut, NoteIn):
    model_config = ConfigDict(from_attributes=True, extra="ignore")


class DocumentOut(Out):
    kind: str
    language: str
    content: str
    generation_method: str
    scan_id: int | None
    generated_at: datetime
    updated_at: datetime


class DocumentSave(In):
    content: Annotated[str, StringConstraints(max_length=1_000_000)]


class GenerateIn(In):
    language: Language = "en"
    replace_edits: bool = False


class RevisionOut(Out):
    id: int
    reason: str
    content: str
    created_at: datetime


class HandoverIn(In):
    language: Language = "en"
    include_notes: bool = True
    include_activity: bool = True
    include_documents: bool = True


class HandoverExportIn(HandoverIn):
    format: Literal["markdown", "zip"] = "zip"


class ExportOut(Out):
    id: int
    format: str
    language: str
    head_commit: str | None
    size_bytes: int
    redaction_count: int
    created_at: datetime


class SettingsOut(BaseModel):
    language: Language | None = None
    theme: Literal["system", "light", "dark"] = "system"
    ai_enabled: bool = False
    ai_base_url: str = "http://127.0.0.1:11434"
    ai_model: str = ""
    ai_allow_remote: bool = False


class SettingsPatch(Patch):
    language: Language | None = None
    theme: Literal["system", "light", "dark"] | None = None
    ai_enabled: bool | None = None
    ai_base_url: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None = None
    ai_model: Annotated[str, StringConstraints(max_length=200)] | None = None
    ai_allow_remote: bool | None = None


class PromptIn(In):
    language: Language = "en"


class SummaryIn(In):
    prompt: Annotated[str, StringConstraints(min_length=1, max_length=100_000)]


class Page[T](BaseModel):
    items: list[T]
    total: int


JsonObject = dict[str, Any]
