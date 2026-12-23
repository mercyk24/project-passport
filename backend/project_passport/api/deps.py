from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Path, Query, Request
from sqlalchemy.orm import Session

from ..config import Config
from ..models import Project
from ..services import get_project


def get_config(request: Request) -> Config:
    return request.app.state.config


def get_db(request: Request) -> Iterator[Session]:
    with request.app.state.sessions() as session:
        yield session


Db = Annotated[Session, Depends(get_db)]
Settings = Annotated[Config, Depends(get_config)]


def _project(db: Db, project_id: Annotated[int, Path(ge=1, le=2**63 - 1)]) -> Project:
    return get_project(db, project_id)


CurrentProject = Annotated[Project, Depends(_project)]
Limit = Annotated[int, Query(ge=1, le=200)]
Offset = Annotated[int, Query(ge=0, le=10_000_000)]
