"""Documents, handover packages, settings and optional AI."""

import hashlib
import re
import unicodedata
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import APIRouter, Query, Request, Response
from sqlalchemy import select

from .. import handover
from ..ai import OllamaProvider
from ..documents import KINDS, digest, split_generated
from ..errors import AppError, not_found
from ..models import DocumentRevision, HandoverExport, Project
from ..schemas import (
    DocumentOut,
    DocumentSave,
    ExportOut,
    GenerateIn,
    HandoverExportIn,
    HandoverIn,
    JsonObject,
    Page,
    PromptIn,
    RevisionOut,
    SettingsOut,
    SettingsPatch,
    SummaryIn,
)
from ..secrets import redact
from ..services import (
    build_context,
    find_document,
    generate_document,
    latest_scan,
    load_settings,
    save_document,
    save_settings,
    saved_documents,
)
from ..texts import Language, text
from .deps import CurrentProject, Db, Settings

router = APIRouter()
Kind = Literal[*KINDS]
AnyLanguage = Annotated[Language, Query()]
MAX_PROMPT = 60_000


def download(content: bytes, media_type: str, project: Project, suffix: str) -> Response:
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "-", project.name).strip(". ") or "project"
    ascii_name = unicodedata.normalize("NFKD", name.replace("đ", "d").replace("Đ", "D"))
    ascii_name = (
        re.sub(r"[^A-Za-z0-9._-]+", "-", ascii_name.encode("ascii", "ignore").decode()).strip("-")
        or "project"
    )
    disposition = (
        f"attachment; filename=\"{ascii_name}-{suffix}\"; filename*=UTF-8''{quote(f'{name}-{suffix}')}"
    )
    return Response(content, media_type=media_type, headers={"Content-Disposition": disposition})


@router.get("/projects/{project_id}/documents", tags=["documents"])
def list_documents(project: CurrentProject, db: Db, language: AnyLanguage = "en") -> JsonObject:
    scan = latest_scan(db, project)
    items = []
    for kind in KINDS:
        row = find_document(db, project.id, kind, language)
        parts = split_generated(row.content) if row else None
        items.append(
            {
                "kind": kind,
                "exists": row is not None,
                "generated_at": row.generated_at.isoformat() if row else None,
                "edited": bool(row and (parts is None or digest(parts[1]) != row.generated_hash)),
                "outdated": bool(row and scan and row.scan_id != scan.id),
            }
        )
    return {"items": items, "total": len(items)}


@router.get("/projects/{project_id}/documents/export", tags=["documents"])
def export_documents(
    project: CurrentProject, db: Db, language: AnyLanguage = "en", kind: Kind | None = None
) -> Response:
    saved = saved_documents(db, project.id, language)
    if kind:
        if kind not in saved:
            raise not_found("document")
        return download(
            redact(saved[kind])[0].encode(), "text/markdown; charset=utf-8", project, f"{kind}.md"
        )
    if not saved:
        raise not_found("document")
    files = {f"{name}.md": redact(content)[0] for name, content in saved.items()}
    return download(handover.zip_files(files), "application/zip", project, "documents.zip")


@router.get("/projects/{project_id}/documents/{kind}", tags=["documents"])
def read_document(project: CurrentProject, kind: Kind, db: Db, language: AnyLanguage = "en") -> DocumentOut:
    row = find_document(db, project.id, kind, language)
    if row is None:
        raise not_found("document")
    return row


@router.put("/projects/{project_id}/documents/{kind}", tags=["documents"])
def write_document(
    project: CurrentProject, kind: Kind, data: DocumentSave, db: Db, language: AnyLanguage = "en"
) -> DocumentOut:
    row = find_document(db, project.id, kind, language)
    if row is None:
        raise not_found("document")
    save_document(db, row, data.content)
    return row


@router.post("/projects/{project_id}/documents/{kind}/generate", tags=["documents"])
def make_document(
    project: CurrentProject, kind: Kind, data: GenerateIn, db: Db, config: Settings
) -> DocumentOut:
    return generate_document(db, project, kind, data.language, data.replace_edits, config)


@router.get("/projects/{project_id}/documents/{kind}/revisions", tags=["documents"])
def list_revisions(
    project: CurrentProject, kind: Kind, db: Db, language: AnyLanguage = "en"
) -> Page[RevisionOut]:
    row = find_document(db, project.id, kind, language)
    if row is None:
        raise not_found("document")
    query = select(DocumentRevision).where(DocumentRevision.document_id == row.id)
    items = list(db.scalars(query.order_by(DocumentRevision.id.desc())))
    return Page(items=items, total=len(items))


def _package(
    project: Project, data: HandoverIn, db: Db, config: Settings
) -> tuple[handover.Package, handover.Context]:
    context = build_context(db, project, data.language, config)
    saved = saved_documents(db, project.id, data.language) if data.include_documents else {}
    return handover.build(context, saved, data.include_notes, data.include_activity), context


@router.post("/projects/{project_id}/handover/preview", tags=["handover"])
def preview_handover(project: CurrentProject, data: HandoverIn, db: Db, config: Settings) -> JsonObject:
    package, context = _package(project, data, db, config)
    return {
        "markdown": package.markdown,
        "files": [{"name": n, "bytes": len(v.encode())} for n, v in package.files.items()],
        "redactions": package.redactions,
        "approximate_tokens": len(package.markdown) // 4,
        "has_scan": context.scan is not None,
        "stale": context.stale,
    }


@router.post("/projects/{project_id}/handover/export", tags=["handover"])
def export_handover(project: CurrentProject, data: HandoverExportIn, db: Db, config: Settings) -> Response:
    package, context = _package(project, data, db, config)
    as_zip = data.format == "zip"
    content = package.zip_bytes() if as_zip else package.markdown.encode()
    db.add(
        HandoverExport(
            project_id=project.id,
            scan_id=context.scan.id if context.scan else None,
            format=data.format,
            language=data.language,
            head_commit=context.scan.head_commit if context.scan else None,
            content_hash=hashlib.sha256(content).hexdigest(),
            size_bytes=len(content),
            redaction_count=package.redactions,
        )
    )
    db.commit()
    if as_zip:
        return download(content, "application/zip", project, "handover.zip")
    return download(content, "text/markdown; charset=utf-8", project, "HANDOVER.md")


@router.get("/projects/{project_id}/handover/exports", tags=["handover"])
def list_exports(project: CurrentProject, db: Db) -> Page[ExportOut]:
    query = select(HandoverExport).where(HandoverExport.project_id == project.id)
    items = list(db.scalars(query.order_by(HandoverExport.id.desc()).limit(50)))
    return Page(items=items, total=len(items))


@router.get("/settings", tags=["settings"])
def read_settings(db: Db) -> SettingsOut:
    return load_settings(db)


@router.patch("/settings", tags=["settings"])
def edit_settings(data: SettingsPatch, db: Db) -> SettingsOut:
    changes = data.model_dump(exclude_unset=True)
    merged = load_settings(db).model_copy(update=changes)
    if {"ai_base_url", "ai_allow_remote", "ai_enabled"} & changes.keys() and merged.ai_enabled:
        OllamaProvider(merged.ai_base_url, merged.ai_allow_remote)  # validates the address, sends nothing
    return save_settings(db, changes)


def _provider(request: Request, db: Db) -> tuple[OllamaProvider, SettingsOut]:
    settings = load_settings(db)
    if not settings.ai_enabled:
        raise AppError("ai_disabled", 409)
    transport = getattr(request.app.state, "ai_transport", None)
    return OllamaProvider(settings.ai_base_url, settings.ai_allow_remote, transport), settings


@router.get("/ai/status", tags=["ai"])
def ai_status(request: Request, db: Db) -> JsonObject:
    try:
        provider, settings = _provider(request, db)
        models = provider.models()
    except AppError as exc:
        state = "disabled" if exc.code == "ai_disabled" else "unavailable"
        return {"state": state, "error": None if state == "disabled" else exc.code, "models": []}
    return {"state": "ready", "error": None, "models": models, "selected": settings.ai_model}


@router.post("/projects/{project_id}/ai/prompt", tags=["ai"])
def ai_prompt(
    project: CurrentProject, data: PromptIn, request: Request, db: Db, config: Settings
) -> JsonObject:
    """The exact text that would be sent, so the user can read and change it first."""
    _provider(request, db)
    options = HandoverIn(language=data.language, include_documents=False, include_notes=False)
    package, _ = _package(project, options, db, config)
    prompt = f"{text(data.language, 'ai.prompt')}\n\n---\n\n{package.markdown}"
    return {"prompt": prompt[:MAX_PROMPT], "shortened": len(prompt) > MAX_PROMPT}


@router.post("/projects/{project_id}/ai/summary", tags=["ai"])
def ai_summary(project: CurrentProject, data: SummaryIn, request: Request, db: Db) -> JsonObject:
    provider, settings = _provider(request, db)
    if not settings.ai_model:
        raise AppError("ai_model_missing", 409)
    db.close()  # generation can take minutes; do not hold a connection
    answer = provider.generate(settings.ai_model, redact(data.prompt)[0])
    return {"text": answer, "origin": "ai", "model": settings.ai_model}
