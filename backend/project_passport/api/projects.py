from typing import Annotated, Any

from fastapi import APIRouter, Query, Response
from sqlalchemy import func, or_, select

from .. import __version__, activity
from ..errors import AppError
from ..git_reader import git_program
from ..models import Issue, Project, Scan, Task, utcnow
from ..scanner import list_level
from ..schemas import JsonObject, Page, ProjectIn, ProjectOut, ProjectPatch, RepositoryIn, ScanOut
from ..services import current_head, git_for, latest_scan, link_repository, run_scan, snapshot_of
from .deps import CurrentProject, Db, Limit, Offset, Settings

router = APIRouter(tags=["projects"])


@router.get("/health")
def health(db: Db) -> JsonObject:
    db.execute(select(1))
    return {"status": "ok", "version": __version__, "git": git_program() is not None}


@router.get("/dashboard")
def dashboard(db: Db) -> JsonObject:
    active = Project.archived_at.is_(None)

    def open_items(model: Any, closed: str, *order: Any) -> tuple[int, list[JsonObject]]:
        query = select(model, Project.name).join(Project).where(active, model.status != closed)
        total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = db.execute(query.order_by(*order, model.updated_at.desc()).limit(8))
        return total, [
            {
                "id": item.id,
                "title": item.title,
                "status": item.status,
                "level": getattr(item, "priority", None) or item.severity,
                "project_id": item.project_id,
                "project_name": name,
            }
            for item, name in rows
        ]

    tasks_total, tasks = open_items(Task, "done", Task.status != "in_progress", Task.priority != "high")
    issues_total, issues = open_items(
        Issue, "resolved", Issue.severity != "critical", Issue.severity != "high"
    )
    recent = db.scalars(
        select(Project).where(active).order_by(Project.updated_at.desc(), Project.id.desc()).limit(6)
    )
    return {
        "projects": db.scalar(select(func.count()).select_from(Project).where(active)),
        "open_tasks": tasks_total,
        "open_issues": issues_total,
        "recent_projects": [ProjectOut.model_validate(p).model_dump(mode="json") for p in recent],
        "tasks": tasks,
        "issues": issues,
    }


@router.get("/projects")
def list_projects(
    db: Db,
    archived: bool = False,
    q: Annotated[str, Query(max_length=200)] = "",
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[ProjectOut]:
    query = select(Project).where(
        Project.archived_at.is_not(None) if archived else Project.archived_at.is_(None)
    )
    if q.strip():
        query = query.where(
            or_(
                Project.name.icontains(q.strip(), autoescape=True),
                Project.description.icontains(q.strip(), autoescape=True),
            )
        )
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(
        query.order_by(Project.updated_at.desc(), Project.id.desc()).limit(limit).offset(offset)
    )
    return Page(items=list(rows), total=total)


@router.post("/projects", status_code=201)
def create_project(data: ProjectIn, db: Db, config: Settings) -> ProjectOut:
    project = Project(**data.model_dump(exclude={"repository_path"}))
    db.add(project)
    db.flush()
    if data.repository_path and data.repository_path.strip():
        link_repository(db, project, data.repository_path, config)
    db.commit()
    return project


@router.get("/projects/{project_id}")
def read_project(project: CurrentProject) -> ProjectOut:
    return project


@router.patch("/projects/{project_id}")
def edit_project(project: CurrentProject, data: ProjectPatch, db: Db) -> ProjectOut:
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(project, key, value)
    db.commit()
    return project


@router.delete("/projects/{project_id}", status_code=204)
def remove_project(project: CurrentProject, db: Db) -> Response:
    """Deletes records in this app only. The repository on disk is not touched."""
    db.delete(project)
    db.commit()
    return Response(status_code=204)


@router.post("/projects/{project_id}/archive")
def archive_project(project: CurrentProject, db: Db) -> ProjectOut:
    project.archived_at = project.archived_at or utcnow()
    db.commit()
    return project


@router.post("/projects/{project_id}/unarchive")
def unarchive_project(project: CurrentProject, db: Db) -> ProjectOut:
    project.archived_at = None
    db.commit()
    return project


@router.put("/projects/{project_id}/repository")
def set_repository(project: CurrentProject, data: RepositoryIn, db: Db, config: Settings) -> ProjectOut:
    link_repository(db, project, data.path, config)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/projects/{project_id}/repository")
def unlink_repository(project: CurrentProject, db: Db) -> ProjectOut:
    project.repository = None
    db.commit()
    return project


@router.post("/projects/{project_id}/scans", status_code=201)
def create_scan(project: CurrentProject, db: Db, config: Settings) -> ScanOut:
    return run_scan(db, project, config)


@router.get("/projects/{project_id}/scans")
def list_scans(project: CurrentProject, db: Db) -> Page[ScanOut]:
    if project.repository is None:
        return Page(items=[], total=0)
    rows = db.scalars(
        select(Scan).where(Scan.repository_id == project.repository.id).order_by(Scan.id.desc())
    )
    items = list(rows)
    return Page(items=items, total=len(items))


@router.get("/projects/{project_id}/scans/latest")
def read_latest_scan(project: CurrentProject, db: Db, config: Settings) -> JsonObject:
    row = latest_scan(db, project)
    head, problem = current_head(project, config) if project.repository else (None, None)
    snapshot = {k: v for k, v in snapshot_of(row).items() if k not in ("files", "activity")} if row else None
    return {
        "scan": ScanOut.model_validate(row).model_dump(mode="json") if row else None,
        "snapshot": snapshot,
        "stale": bool(row and problem is None and head != row.head_commit),
        "current_commit": head,
        "repository_error": problem,
    }


@router.get("/projects/{project_id}/tree")
def read_tree(
    project: CurrentProject, db: Db, path: Annotated[str, Query(max_length=4096)] = ""
) -> JsonObject:
    row = latest_scan(db, project)
    if row is None:
        raise AppError("scan_required", 409)
    return {"path": path.strip("/"), "items": list_level(snapshot_of(row), path)}


@router.get("/projects/{project_id}/git/commits")
def read_commits(
    project: CurrentProject,
    config: Settings,
    branch: Annotated[str | None, Query(max_length=1000)] = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> JsonObject:
    items, total = activity.commits(git_for(project, config), limit, offset, branch)
    return {"items": items, "total": total}


@router.get("/projects/{project_id}/git/summary")
def read_summary(project: CurrentProject, config: Settings) -> JsonObject:
    return activity.summary(git_for(project, config))


@router.get("/projects/{project_id}/git/branches")
def read_branches(project: CurrentProject, config: Settings) -> JsonObject:
    items = activity.branches(git_for(project, config))
    return {"items": items, "total": len(items)}
