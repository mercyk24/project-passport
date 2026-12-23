"""The same five routes for each kind of record."""

from typing import Annotated, Any

from fastapi import APIRouter, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from .. import schemas as s
from ..errors import AppError, not_found
from .deps import CurrentProject, Db, Limit, Offset

router = APIRouter(prefix="/projects/{project_id}", tags=["knowledge"])
_LINKS = {"milestone_id": m.Milestone, "superseded_by_id": m.Decision}


def _find(db: Session, model: Any, project_id: int, item_id: int, kind: str) -> Any:
    item = db.get(model, item_id)
    if item is None or item.project_id != project_id:
        raise not_found(kind)
    return item


def _check_links(db: Session, project_id: int, values: dict[str, Any], item_id: int | None = None) -> None:
    """A linked record must belong to the same project, and not be the record itself."""
    for field, model in _LINKS.items():
        if (target := values.get(field)) is None:
            continue
        linked = db.get(model, target)
        if (
            linked is None
            or linked.project_id != project_id
            or (field == "superseded_by_id" and target == item_id)
        ):
            raise AppError("invalid_link", 422, field=field)


def _add_routes(name: str, model: Any, create: Any, patch: Any, out: Any) -> None:
    kind = name.removesuffix("s")

    def list_items(
        project: CurrentProject,
        db: Db,
        status: Annotated[str | None, Query(max_length=20)] = None,
        limit: Limit = 200,
        offset: Offset = 0,
    ) -> Any:
        query = select(model).where(model.project_id == project.id)
        if status and hasattr(model, "status"):
            query = query.where(model.status == status)
        total = db.scalar(select(func.count()).select_from(query.subquery()))
        rows = db.scalars(
            query.order_by(model.created_at.desc(), model.id.desc()).limit(limit).offset(offset)
        )
        return {"items": list(rows), "total": total}

    def create_item(project: CurrentProject, data: Any, db: Db) -> Any:
        values = data.model_dump()
        _check_links(db, project.id, values)
        item = model(project_id=project.id, **values)
        project.updated_at = m.utcnow()
        db.add(item)
        db.commit()
        return item

    def edit_item(project: CurrentProject, item_id: s.RecordId, data: Any, db: Db) -> Any:
        item = _find(db, model, project.id, item_id, kind)
        values = data.model_dump(exclude_unset=True)
        _check_links(db, project.id, values, item_id)
        for key, value in values.items():
            setattr(item, key, value)
        project.updated_at = m.utcnow()
        db.commit()
        return item

    def delete_item(project: CurrentProject, item_id: s.RecordId, db: Db) -> Response:
        db.delete(_find(db, model, project.id, item_id, kind))
        db.commit()
        return Response(status_code=204)

    create_item.__annotations__["data"] = create
    edit_item.__annotations__["data"] = patch
    add = router.add_api_route
    add(f"/{name}", list_items, methods=["GET"], response_model=s.Page[out], name=f"list_{name}")
    add(f"/{name}", create_item, methods=["POST"], response_model=out, status_code=201, name=f"create_{kind}")
    add(f"/{name}/{{item_id}}", edit_item, methods=["PATCH"], response_model=out, name=f"edit_{kind}")
    add(f"/{name}/{{item_id}}", delete_item, methods=["DELETE"], status_code=204, name=f"delete_{kind}")


_add_routes("tasks", m.Task, s.TaskIn, s.TaskPatch, s.TaskOut)
_add_routes("issues", m.Issue, s.IssueIn, s.IssuePatch, s.IssueOut)
_add_routes("decisions", m.Decision, s.DecisionIn, s.DecisionPatch, s.DecisionOut)
_add_routes("notes", m.Note, s.NoteIn, s.NotePatch, s.NoteOut)
_add_routes("milestones", m.Milestone, s.MilestoneIn, s.MilestonePatch, s.MilestoneOut)
