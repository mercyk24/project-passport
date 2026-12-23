"""Rules that turn file names and manifests into labelled facts."""

import json
import re
import tomllib
from collections.abc import Callable, Iterable
from typing import Any
from xml.etree import ElementTree

LANGUAGES = {
    "py": "Python", "pyi": "Python", "ipynb": "Jupyter Notebook", "js": "JavaScript", "jsx": "JavaScript",
    "mjs": "JavaScript", "cjs": "JavaScript", "ts": "TypeScript", "tsx": "TypeScript", "mts": "TypeScript",
    "cts": "TypeScript", "java": "Java", "kt": "Kotlin", "kts": "Kotlin", "go": "Go", "rs": "Rust", "c": "C",
    "h": "C", "cc": "C++", "cpp": "C++", "cxx": "C++", "hpp": "C++", "hh": "C++", "cs": "C#", "fs": "F#",
    "vb": "Visual Basic", "php": "PHP", "rb": "Ruby", "swift": "Swift", "m": "Objective-C", "scala": "Scala",
    "dart": "Dart", "lua": "Lua", "r": "R", "jl": "Julia", "ex": "Elixir", "exs": "Elixir", "erl": "Erlang",
    "hs": "Haskell", "clj": "Clojure", "pl": "Perl", "sh": "Shell", "bash": "Shell", "zsh": "Shell",
    "ps1": "PowerShell", "bat": "Batch", "cmd": "Batch", "sql": "SQL", "html": "HTML", "htm": "HTML",
    "css": "CSS", "scss": "SCSS", "sass": "Sass", "less": "Less", "vue": "Vue", "svelte": "Svelte",
    "astro": "Astro", "zig": "Zig", "nim": "Nim", "sol": "Solidity", "tf": "Terraform", "proto": "Protocol Buffers",
    "graphql": "GraphQL", "asm": "Assembly", "gd": "GDScript",
}  # fmt: skip

VENDORED_DIRS = frozenset(
    {"node_modules", "vendor", "third_party", "bower_components", "dist", "build", "target", "venv", ".venv"}
)
TEST_DIRS = frozenset({"test", "tests", "__tests__", "spec", "specs", "e2e", "testing"})
DOC_DIRS = frozenset({"doc", "docs", "documentation"})
_TEST_FILE = re.compile(
    r"(?:^test_.+\.py|.+_test\.(?:py|go|dart|exs)|.+\.(?:test|spec)\.[cm]?[jt]sx?|.+Tests?\.(?:java|kt|cs))$"
)
_DOC_NAMES = re.compile(
    r"(?:readme|contributing|changelog|changes|history|license|licence|copying|security|code_of_conduct|"
    r"authors|support|architecture|roadmap|agents|claude|gemini)(?:[._-].*)?$",
    re.I,
)
DIRECTORY_ROLES = {
    "src": "source", "lib": "source", "app": "source", "pkg": "source", "internal": "source", "packages": "source",
    "frontend": "frontend", "client": "frontend", "web": "frontend", "ui": "frontend",
    "backend": "backend", "server": "backend", "api": "backend",
    "scripts": "scripts", "tools": "scripts", "bin": "scripts",
    "config": "config", "configs": "config", ".github": "ci", ".gitlab": "ci",
    "migrations": "database", "db": "database", "database": "database",
    "assets": "assets", "public": "assets", "static": "assets", "examples": "examples",
    **dict.fromkeys(TEST_DIRS, "tests"), **dict.fromkeys(DOC_DIRS, "docs"),
}  # fmt: skip

_NPM = {
    "react": ("React", "framework"), "next": ("Next.js", "framework"), "vue": ("Vue", "framework"),
    "nuxt": ("Nuxt", "framework"), "svelte": ("Svelte", "framework"), "@angular/core": ("Angular", "framework"),
    "solid-js": ("Solid", "framework"), "astro": ("Astro", "framework"), "express": ("Express", "framework"),
    "fastify": ("Fastify", "framework"), "@nestjs/core": ("NestJS", "framework"), "hono": ("Hono", "framework"),
    "electron": ("Electron", "framework"), "react-native": ("React Native", "framework"),
    "expo": ("Expo", "framework"), "react-router": ("React Router", "library"),
    "react-router-dom": ("React Router", "library"),
    "@tanstack/react-query": ("TanStack Query", "library"), "i18next": ("i18next", "library"),
    "tailwindcss": ("Tailwind CSS", "library"), "typescript": ("TypeScript", "tool"), "vite": ("Vite", "tool"),
    "webpack": ("webpack", "tool"), "eslint": ("ESLint", "tool"), "prettier": ("Prettier", "tool"),
    "jest": ("Jest", "testing"), "vitest": ("Vitest", "testing"), "mocha": ("Mocha", "testing"),
    "@playwright/test": ("Playwright", "testing"), "cypress": ("Cypress", "testing"),
    "prisma": ("Prisma", "database"), "typeorm": ("TypeORM", "database"), "drizzle-orm": ("Drizzle", "database"),
    "mongoose": ("Mongoose", "database"), "pg": ("PostgreSQL client", "database"),
}  # fmt: skip
_PYTHON = {
    "fastapi": ("FastAPI", "framework"), "django": ("Django", "framework"), "flask": ("Flask", "framework"),
    "starlette": ("Starlette", "framework"), "streamlit": ("Streamlit", "framework"),
    "scrapy": ("Scrapy", "framework"), "pydantic": ("Pydantic", "library"), "numpy": ("NumPy", "library"),
    "pandas": ("pandas", "library"), "torch": ("PyTorch", "library"), "tensorflow": ("TensorFlow", "library"),
    "scikit-learn": ("scikit-learn", "library"), "sqlalchemy": ("SQLAlchemy", "database"),
    "alembic": ("Alembic", "database"), "psycopg": ("PostgreSQL client", "database"),
    "psycopg2": ("PostgreSQL client", "database"), "psycopg2-binary": ("PostgreSQL client", "database"),
    "pytest": ("pytest", "testing"), "ruff": ("Ruff", "tool"), "mypy": ("mypy", "tool"), "black": ("Black", "tool"),
    "celery": ("Celery", "library"),
}  # fmt: skip
_OTHER = {
    "gin-gonic/gin": ("Gin", "framework"), "labstack/echo": ("Echo", "framework"),
    "gofiber/fiber": ("Fiber", "framework"), "axum": ("Axum", "framework"), "actix-web": ("Actix Web", "framework"),
    "rocket": ("Rocket", "framework"), "tokio": ("Tokio", "library"), "laravel/framework": ("Laravel", "framework"),
    "symfony/framework-bundle": ("Symfony", "framework"), "phpunit/phpunit": ("PHPUnit", "testing"),
    "rails": ("Ruby on Rails", "framework"), "rspec": ("RSpec", "testing"), "flutter": ("Flutter", "framework"),
    "spring-boot": ("Spring Boot", "framework"), "junit": ("JUnit", "testing"),
    "Microsoft.NET.Sdk.Web": ("ASP.NET Core", "framework"), "xunit": ("xUnit", "testing"),
    "xunit.v3": ("xUnit", "testing"),
    "Microsoft.EntityFrameworkCore": ("Entity Framework Core", "database"),
}  # fmt: skip

_FILE_TOOLS: tuple[tuple[re.Pattern[str], str, str], ...] = (
    (re.compile(r"^(?:.*\.)?Dockerfile(?:\..+)?$|^Containerfile$", re.I), "Docker", "deployment"),
    (re.compile(r"^(?:docker-)?compose(?:\..+)?\.ya?ml$", re.I), "Docker Compose", "deployment"),
    (re.compile(r"^\.gitlab-ci\.yml$"), "GitLab CI", "ci"),
    (re.compile(r"^Jenkinsfile$"), "Jenkins", "ci"),
    (re.compile(r"^pnpm-lock\.yaml$"), "pnpm", "tool"),
    (re.compile(r"^yarn\.lock$"), "Yarn", "tool"),
    (re.compile(r"^package-lock\.json$"), "npm", "tool"),
    (re.compile(r"^uv\.lock$"), "uv", "tool"),
    (re.compile(r"^poetry\.lock$"), "Poetry", "tool"),
    (re.compile(r"^alembic\.ini$"), "Alembic", "database"),
    (re.compile(r"^tsconfig(?:\..+)?\.json$"), "TypeScript", "tool"),
)


def language_of(name: str, cpp_headers: bool = False) -> str | None:
    extension = name.rpartition(".")[2].lower() if "." in name else ""
    return "C++" if cpp_headers and extension == "h" else LANGUAGES.get(extension)


def is_vendored(path: str) -> bool:
    return any(part in VENDORED_DIRS for part in path.lower().split("/")[:-1])


def has_cpp_headers(paths: Iterable[str]) -> bool:
    """C and C++ share the .h extension. Count it as C++ only if there are C++ sources and no C sources."""
    found = {p.rpartition(".")[2].lower() for p in paths if not is_vendored(p)}
    return "c" not in found and not found.isdisjoint({"cc", "cpp", "cxx"})


def is_test_file(name: str) -> bool:
    return bool(_TEST_FILE.match(name))


def is_document(path: str) -> bool:
    *parents, name = path.split("/")
    if _DOC_NAMES.match(name) and language_of(name) is None:
        return True
    in_docs = any(part.lower() in DOC_DIRS for part in parents)
    return in_docs and name.lower().endswith((".md", ".mdx", ".rst", ".adoc", ".txt"))


def file_tool(path: str) -> tuple[str, str] | None:
    if re.match(r"^\.github/workflows/[^/]+\.ya?ml$", path):
        return "GitHub Actions", "ci"
    name = path.rpartition("/")[2]
    return next(((label, category) for rx, label, category in _FILE_TOOLS if rx.match(name)), None)


class Manifest:
    """Facts read from one manifest file."""

    def __init__(self) -> None:
        self.name: str | None = None
        self.description: str | None = None
        self.version: str | None = None
        self.license: str | None = None
        self.stack: list[tuple[str, str]] = []
        self.scripts: dict[str, str] = {}
        self.runtime: list[tuple[str, str]] = []

    def match(self, names: Any, table: dict[str, tuple[str, str]]) -> None:
        for name in names:
            if found := table.get(str(name)):
                self.stack.append(found)


def _text(value: Any, limit: int = 500) -> str | None:
    return value.strip()[:limit] if isinstance(value, str) and value.strip() else None


def _table(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _requirement_name(line: Any) -> str:
    found = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", str(line))
    return re.sub(r"[-_.]+", "-", found.group(1)).lower() if found else ""


def _package_json(text: str, m: Manifest) -> None:
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("not an object")
    m.name, m.description, m.version = (_text(data.get(k)) for k in ("name", "description", "version"))
    m.license = _text(data.get("license"))
    for key in ("dependencies", "devDependencies", "peerDependencies"):
        m.match(_table(data.get(key)), _NPM)
    m.scripts = {str(k): v[:300] for k, v in _table(data.get("scripts")).items() if isinstance(v, str)}
    if node := _text(_table(data.get("engines")).get("node"), 50):
        m.runtime.append(("Node.js", node))


def _pyproject(text: str, m: Manifest) -> None:
    data = tomllib.loads(text)
    project, poetry = _table(data.get("project")), _table(_table(data.get("tool")).get("poetry"))
    source = project or poetry
    m.name, m.description, m.version = (_text(source.get(k)) for k in ("name", "description", "version"))
    lic = source.get("license")
    m.license = _text(lic.get("text") if isinstance(lic, dict) else lic, 100)
    requirements = list(project.get("dependencies") or [])
    for group in (_table(project.get("optional-dependencies")), _table(data.get("dependency-groups"))):
        for items in group.values():
            requirements += [i for i in items if isinstance(i, str)]
    requirements += list(_table(poetry.get("dependencies")))
    for group in _table(poetry.get("group")).values():
        requirements += list(_table(_table(group).get("dependencies")))
    m.match(map(_requirement_name, requirements), _PYTHON)
    if python := _text(project.get("requires-python"), 50):
        m.runtime.append(("Python", python))
    for name, target in _table(project.get("scripts")).items():
        m.scripts[str(name)] = str(target)[:300]


def _requirements(text: str, m: Manifest) -> None:
    lines = (line for line in text.splitlines() if not line.lstrip().startswith(("#", "-")))
    m.match(map(_requirement_name, lines), _PYTHON)


def _cargo(text: str, m: Manifest) -> None:
    data = tomllib.loads(text)
    package = _table(data.get("package"))
    m.name, m.description, m.version = (_text(package.get(k)) for k in ("name", "description", "version"))
    m.license = _text(package.get("license"))
    m.match(_table(data.get("dependencies")), _OTHER)


def _go_mod(text: str, m: Manifest) -> None:
    if found := re.search(r"^module[ \t]+(\S+)", text, re.M):
        m.name = found.group(1)[:300]
    if found := re.search(r"^go[ \t]+(\S+)", text, re.M):
        m.runtime.append(("Go", found.group(1)[:20]))
    m.stack += [label for key, label in _OTHER.items() if "/" in key and f"github.com/{key}" in text]


def _composer(text: str, m: Manifest) -> None:
    data = _table(json.loads(text))
    m.name, m.description = _text(data.get("name")), _text(data.get("description"))
    m.match([*_table(data.get("require")), *_table(data.get("require-dev"))], _OTHER)


def _gemfile(text: str, m: Manifest) -> None:
    m.match(re.findall(r"^[ \t]*gem[ \t]+[\"']([\w-]+)", text, re.M), _OTHER)


def _pubspec(text: str, m: Manifest) -> None:
    for key in ("name", "description", "version"):
        if found := re.search(rf"^{key}:[ \t]*(.+)$", text, re.M):
            setattr(m, key, _text(found.group(1).strip("\"' ")))
    if re.search(r"^[ \t]+sdk:[ \t]*flutter\b", text, re.M):
        m.stack.append(_OTHER["flutter"])


def _jvm(text: str, m: Manifest) -> None:
    m.stack += [_OTHER[key] for key in ("spring-boot", "junit") if key in text]


def _csproj(text: str, m: Manifest) -> None:
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError("entities are not accepted")
    root = ElementTree.fromstring(text)  # noqa: S314 - entity declarations rejected above
    m.match([root.get("Sdk", "")], _OTHER)
    m.match((node.get("Include", "") for node in root.iter("PackageReference")), _OTHER)
    if framework := root.findtext(".//TargetFramework"):
        m.runtime.append((".NET", framework[:50]))


def _makefile(text: str, m: Manifest) -> None:
    for target in re.findall(r"^([A-Za-z][\w-]*)[ \t]*:(?!=)", text, re.M)[:40]:
        m.scripts.setdefault(target, "")


Reader = Callable[[str, Manifest], None]
_READERS: dict[str, tuple[Reader, str]] = {
    "package.json": (_package_json, "npm"),
    "pyproject.toml": (_pyproject, "python"),
    "cargo.toml": (_cargo, "cargo"),
    "go.mod": (_go_mod, "go"),
    "composer.json": (_composer, "composer"),
    "gemfile": (_gemfile, "bundler"),
    "pubspec.yaml": (_pubspec, "dart"),
    "pom.xml": (_jvm, "maven"),
    "build.gradle": (_jvm, "gradle"),
    "build.gradle.kts": (_jvm, "gradle"),
    "makefile": (_makefile, "make"),
}


def manifest_reader(name: str) -> tuple[Reader, str] | None:
    lower = name.lower()
    if re.match(r"^requirements[\w.-]*\.txt$", lower):
        return _requirements, "pip"
    if lower.endswith(".csproj"):
        return _csproj, "dotnet"
    return _READERS.get(lower)
