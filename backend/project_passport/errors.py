"""Errors carry stable codes; the interface translates them."""

from typing import Any


class AppError(Exception):
    def __init__(self, code: str, status: int = 400, **params: Any) -> None:
        super().__init__(code)
        self.code = code
        self.status = status
        self.params = params


def not_found(kind: str) -> AppError:
    return AppError("not_found", 404, kind=kind)
