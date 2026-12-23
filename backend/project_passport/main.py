"""Application factory."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from starlette.exceptions import HTTPException

from . import __version__
from .api import knowledge, outputs, projects
from .config import Config
from .db import make_engine, prepare_database
from .errors import AppError
from .request_guard import RequestGuard

log = logging.getLogger("project_passport")
API = "/api/v1"


def _error(code: str, status: int, **params: object) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "params": params}}, status)


def create_app(config: Config | None = None) -> FastAPI:
    config = config or Config.from_env()
    engine = make_engine(config)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        prepare_database(engine)
        yield
        engine.dispose()

    # The interactive docs page loads scripts from the Internet, so only the schema is served.
    app = FastAPI(
        title="Project Passport",
        version=__version__,
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=f"{API}/openapi.json",
    )
    app.state.config = config
    app.state.sessions = sessionmaker(engine, expire_on_commit=False)

    @app.exception_handler(AppError)
    def app_error(_: Request, exc: AppError) -> JSONResponse:
        return _error(exc.code, exc.status, **exc.params)

    @app.exception_handler(RequestValidationError)
    def invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
        fields = sorted({".".join(str(p) for p in e["loc"][1:]) for e in exc.errors()})
        return _error("invalid_input", 422, fields=fields)

    @app.exception_handler(HTTPException)
    def http_error(_: Request, exc: HTTPException) -> JSONResponse:
        return _error("not_found" if exc.status_code == 404 else "request_failed", exc.status_code)

    @app.exception_handler(IntegrityError)
    def conflict(_: Request, exc: IntegrityError) -> JSONResponse:
        return _error("conflict", 409)

    @app.exception_handler(SQLAlchemyError)
    def database_error(_: Request, exc: SQLAlchemyError) -> JSONResponse:
        log.error("Database error: %s", type(exc).__name__, exc_info=exc)
        return _error("database_error", 500)

    for module in (projects, knowledge, outputs):
        app.include_router(module.router, prefix=API)

    static = config.static_dir.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def interface(path: str) -> FileResponse:
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404)
        target = (static / path).resolve()
        if path and target.is_relative_to(static) and target.is_file():
            cache = "public, max-age=31536000, immutable" if path.startswith("assets/") else "no-cache"
            return FileResponse(target, headers={"Cache-Control": cache})
        index = static / "index.html"
        if path.startswith("assets/") or not index.is_file():
            raise HTTPException(404)
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    app.add_middleware(RequestGuard, allowed_hosts=config.allowed_hosts)
    return app
