"""Builds a read-only snapshot of a repository.

Snapshot facts look like {"name", "confidence": "verified" | "inferred", "sources": [paths]}.
"""

import re
import time
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import detection as d
from .config import Config
from .errors import AppError
from .git_reader import GitReader
from .paths import RepoFiles
from .secrets import is_sensitive_path, redact_value

SNAPSHOT_VERSION = 1
MAX_MANIFESTS = 60
MAX_SOURCES = 5


@dataclass
class ScanResult:
    snapshot: dict[str, Any]
    head: str | None
    branch: str | None
    file_count: int
    excluded_count: int
    total_bytes: int
    complete: bool


def _depth(path: str) -> tuple[int, str]:
    return path.count("/"), path


def _readme_summary(text: str) -> dict[str, str | None]:
    """First heading and first ordinary paragraph, with markup removed."""
    text = re.sub(r"<!--.*?-->", "", text[:20_000], flags=re.S)
    title = re.search(r"^#\s+(.+)$", text, re.M) or re.search(r"^(.+)\n=+\s*$", text, re.M)
    paragraph = None
    in_code = False
    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        fenced = block.count("```") % 2 == 1
        if in_code or fenced or not block or re.match(r"[#<|\-*+>=`!\[]|\d+\.", block) or "\n=" in block:
            in_code ^= fenced
            continue
        paragraph = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", " ".join(block.split()))
        paragraph = re.sub(r"(?<![\w`*])(\*\*|__)(?=\S)(.+?)(?<=\S)\1(?![\w`*])", r"\2", paragraph[:2000])
        break
    return {
        "title": re.sub(r"[*_`]", "", title.group(1)).strip()[:200] if title else None,
        "excerpt": paragraph[:600] if paragraph else None,
    }


def _install_command(kind: str, folder_files: set[str]) -> str | None:
    if kind == "npm":
        if "pnpm-lock.yaml" in folder_files:
            return "pnpm install"
        if "yarn.lock" in folder_files:
            return "yarn install"
        return "npm ci" if "package-lock.json" in folder_files else "npm install"
    return {
        "python": "uv sync" if "uv.lock" in folder_files else "pip install -e .",
        "cargo": "cargo build",
        "go": "go build ./...",
        "composer": "composer install",
        "bundler": "bundle install",
        "maven": "mvn verify",
        "gradle": "gradle build",
        "dotnet": "dotnet build",
    }.get(kind)


def scan(root: Path, config: Config) -> ScanResult:
    deadline = time.monotonic() + config.scan_seconds
    git = GitReader(root, config.git_seconds)
    git.verify()
    head, branch = git.head(), git.branch()
    reader = RepoFiles(root)

    files: list[tuple[str, int]] = []
    sensitive = links = 0
    complete = True
    for raw in git.files():
        if len(files) >= config.max_files or time.monotonic() > deadline:
            complete = False
            break
        relative = raw.decode("utf-8", errors="surrogateescape")
        if relative.endswith("/"):
            continue  # a nested repository
        if is_sensitive_path(relative):
            sensitive += 1
            continue
        try:
            size = reader.size(relative)
        except (OSError, ValueError):
            continue  # tracked but deleted, or not readable
        if size is None:
            links += 1
            continue
        files.append((relative, size))
    files.sort()

    warnings: list[dict[str, str]] = []
    stack: dict[str, dict[str, Any]] = {}

    def add_stack(label: str, category: str, source: str) -> None:
        fact = stack.setdefault(
            label, {"name": label, "category": category, "confidence": "verified", "sources": []}
        )
        if source not in fact["sources"] and len(fact["sources"]) < MAX_SOURCES:
            fact["sources"].append(source)

    languages: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    folders: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    names_by_folder: dict[str, set[str]] = defaultdict(set)
    tests: dict[str, str] = {}
    documents: list[str] = []
    manifests: list[str] = []
    cpp_headers = d.has_cpp_headers(path for path, _ in files)
    for path, size in files:
        parent, _, name = path.rpartition("/")
        names_by_folder[parent].add(name)
        if parent:
            top = path.split("/")[0]
            folders[top][0] += 1
            folders[top][1] += size
        if d.is_vendored(path):
            continue
        if language := d.language_of(name, cpp_headers):
            languages[language][0] += 1
            languages[language][1] += size
        parts = parent.split("/") if parent else []
        test_at = next((i for i, part in enumerate(parts) if part.lower() in d.TEST_DIRS), None)
        if test_at is not None:
            tests.setdefault("/".join(parts[: test_at + 1]), "directory_name")
        elif d.is_test_file(name):
            tests.setdefault(parent or ".", "file_name")
        if d.is_document(path):
            documents.append(path)
        if tool := d.file_tool(path):
            add_stack(*tool, path)
        if d.manifest_reader(name):
            manifests.append(path)

    commands: list[dict[str, str]] = []
    metadata: list[dict[str, Any]] = []
    runtimes: list[dict[str, Any]] = []
    manifests.sort(key=_depth)
    for path in manifests[:MAX_MANIFESTS]:
        parent, _, name = path.rpartition("/")
        read, kind = d.manifest_reader(name)  # type: ignore[misc]
        manifest = d.Manifest()
        try:
            read(reader.read_text(path), manifest)
        except (OSError, AppError):
            warnings.append({"code": "file_unreadable", "path": path})
            continue
        except Exception:  # noqa: BLE001 - any parser failure means the manifest is malformed
            warnings.append({"code": "manifest_invalid", "path": path})
            continue
        for label, category in manifest.stack:
            add_stack(label, category, path)
        runtimes += [
            {"name": n, "version": v, "confidence": "verified", "sources": [path]}
            for n, v in manifest.runtime
        ]
        if manifest.name or manifest.description:
            metadata.append(
                {
                    "name": manifest.name,
                    "description": manifest.description,
                    "version": manifest.version,
                    "license": manifest.license,
                    "source": path,
                }
            )
        folder = parent or "."
        if install := _install_command(kind, names_by_folder[parent]):
            commands.append(
                {
                    "purpose": "install",
                    "command": install,
                    "folder": folder,
                    "confidence": "inferred",
                    "source": path,
                }
            )
        for script, body in list(manifest.scripts.items())[:40]:
            command = {"npm": f"npm run {script}", "make": f"make {script}"}.get(kind, script)
            commands.append(
                {
                    "purpose": "script",
                    "command": command,
                    "detail": body,
                    "folder": folder,
                    "confidence": "verified",
                    "source": path,
                }
            )
    if len(manifests) > MAX_MANIFESTS:
        warnings.append({"code": "manifests_skipped", "path": str(len(manifests) - MAX_MANIFESTS)})

    readme: dict[str, Any] | None = None
    candidates = [p for p in documents if re.match(r"readme(\.|$)", p.rpartition("/")[2], re.I)]
    if candidates:
        path = min(candidates, key=_depth)
        try:
            readme = {"path": path, **_readme_summary(reader.read_text(path))}
        except (OSError, AppError):
            warnings.append({"code": "file_unreadable", "path": path})

    language_bytes = sum(size for _, size in languages.values()) or 1
    snapshot = {
        "version": SNAPSHOT_VERSION,
        "repository_name": root.name,
        "files": [[path, size] for path, size in files],
        "counts": {
            "files": len(files),
            "bytes": sum(size for _, size in files),
            "sensitive": sensitive,
            "links": links,
        },
        "languages": [
            {"name": n, "files": c, "bytes": b, "percent": round(100 * b / language_bytes, 1)}
            for n, (c, b) in sorted(languages.items(), key=lambda kv: -kv[1][1])
        ],
        "stack": sorted(stack.values(), key=lambda f: (f["category"], f["name"].lower())),
        "runtimes": runtimes,
        "metadata": metadata,
        "commands": commands,
        "readme": readme,
        "documents": sorted(documents, key=_depth)[:200],
        "tests": [
            {"path": p, "reason": r, "confidence": "inferred", "sources": [p]}
            for p, r in sorted(tests.items(), key=lambda kv: _depth(kv[0]))[:50]
        ],
        "directories": [
            {
                "path": p,
                "files": c,
                "bytes": b,
                "role": d.DIRECTORY_ROLES.get(p.lower()),
                "confidence": "inferred",
            }
            for p, (c, b) in sorted(folders.items(), key=lambda kv: (-kv[1][0], kv[0]))[:60]
        ],
        "warnings": warnings,
    }
    # File names that are not valid UTF-8 cannot be stored as JSON text.
    snapshot = _clean(redact_value(snapshot))
    return ScanResult(
        snapshot, head, branch, len(files), sensitive + links, snapshot["counts"]["bytes"], complete
    )


def _clean(value: Any) -> Any:
    if isinstance(value, str):
        return value.encode("utf-8", "replace").decode("utf-8")
    if isinstance(value, list):
        return [_clean(v) for v in value]
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items()}
    return value


def list_level(snapshot: dict[str, Any], folder: str) -> list[dict[str, Any]]:
    """Children of one folder in the snapshot, folders first."""
    prefix = f"{folder.strip('/')}/" if folder.strip("/") else ""
    folders: Counter[str] = Counter()
    sizes: Counter[str] = Counter()
    entries: list[dict[str, Any]] = []
    cpp_headers = d.has_cpp_headers(path for path, _ in snapshot.get("files", []))
    for path, size in snapshot.get("files", []):
        if not path.startswith(prefix):
            continue
        child, slash, _ = path[len(prefix) :].partition("/")
        if slash:
            folders[child] += 1
            sizes[child] += size
        else:
            entries.append(
                {
                    "name": child,
                    "path": path,
                    "type": "file",
                    "size": size,
                    "language": d.language_of(child, cpp_headers),
                }
            )
    return [
        {"name": n, "path": prefix + n, "type": "folder", "size": sizes[n], "files": c}
        for n, c in sorted(folders.items())
    ] + entries
