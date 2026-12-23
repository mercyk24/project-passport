"""Translated text for generated documents. Missing keys fall back to English."""

import json
from functools import cache
from pathlib import Path
from typing import Any, Literal

Language = Literal["en", "vi"]
LANGUAGES: tuple[Language, ...] = ("en", "vi")


@cache
def table(language: str) -> dict[str, str]:
    return json.loads((Path(__file__).parent / "locales" / f"{language}.json").read_text("utf-8"))


def text(language: str, key: str, **params: Any) -> str:
    template = table(language).get(key) or table("en").get(key, key)
    for name, value in params.items():
        template = template.replace(f"{{{name}}}", str(value))
    return template
