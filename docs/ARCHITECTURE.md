# Architecture

Status: approved and implemented in 0.1.0. Reasons for each choice are in [DECISIONS.md](DECISIONS.md).

## Overview

One Python process serves both the API and the built web interface on `127.0.0.1`. Data lives in one SQLite file in the user's data folder, never in a scanned repository.

```mermaid
flowchart LR
  UI[React interface] -->|JSON, same origin| API[FastAPI]
  API --> SVC[Services]
  SVC --> DB[(SQLite)]
  SVC --> GUARD[Path and secret guard]
  GUARD --> GIT[Hardened Git reader]
  GUARD --> FS[File reader]
  GIT --> REPO[(User repository, read-only)]
  FS --> REPO
  SVC -. off by default .-> AI[AI adapter]
  AI -.-> OLLAMA[Ollama]
```

## Backend modules

| Module | Responsibility | May touch the repository? |
|---|---|---|
| `api` | HTTP routes, validation, error codes | No |
| `paths`, `secrets`, `request_guard` | Path containment, sensitive-file rules, redaction, request checks | Read, for `paths` only |
| `git_reader` | The only place that starts `git` | Read |
| `scanner`, `detection` | File inventory and detection; produces a snapshot | Read, through `paths` |
| `activity` | Commits, contributors, branches, change statistics | Through `git_reader` |
| `api/knowledge` | Tasks, issues, decisions, notes, milestones | No |
| `services` | Joins database work and repository reads | Through the modules above |
| `documents` | Builds and merges Markdown | No, uses the snapshot |
| `handover` | Assembles, redacts and packages context | Reads HEAD only, for freshness |
| `ai` | Provider interface and Ollama provider | No, receives prepared text |

Documents and handover read a **stored snapshot**, not live files. This makes output repeatable and traceable to one commit.

## Main flows

**Scan**
1. Resolve the path, find the Git root and check it is allowed.
2. List tracked and unignored files with Git, which gives exact `.gitignore` behaviour.
3. Drop links, junctions, files outside the root and sensitive names.
4. Read only known manifests and the README, with a size limit. Other files contribute name and size only.
5. Store a snapshot in which each fact has a value, a confidence (`verified` or `inferred`) and source paths.

Scans run in the request, with file-count and time limits. A job queue is unnecessary at the measured speeds. If a limit is reached, the snapshot is marked incomplete and the interface says so.

**Document generation**

Each generated part sits between marker comments. Regeneration replaces only that part and keeps everything outside it. If the user edited inside the markers, the app asks before replacing. The previous version is always kept as a revision.

**Handover**

Snapshot (which includes a Git summary) + knowledge records + user's current focus → redaction → `HANDOVER.md`. The ZIP adds `context.json` (versioned format), saved documents and a short usage note. "Next actions" come from task status and priority, not from AI.

## Provenance labels

| Label | Meaning |
|---|---|
| Verified | Read directly from a named file or commit |
| Inferred | Derived by a rule, such as a directory called `tests` |
| Recorded | Entered by the user |
| AI-generated | Produced by a model; never mixed into the other three |

## Frontend

React, TypeScript, Vite, Tailwind CSS, shadcn/ui-style components, React Router, TanStack Query and i18next. TanStack Query holds server state; there is no separate global store. A change stays pending until the affected data has been loaded again, so an editor never opens old text. Dialogs use the browser's `<dialog>` element. The API returns error **codes**, which the interface translates.

Pages: Dashboard, Projects, Settings and, inside a project, Overview, Explorer, Git Activity, Documentation, Tasks and Issues, Decisions, and Handover.

## Languages

Interface text lives in `en.json` and `vi.json`. Document templates have their own pair on the backend. Missing keys fall back to English, and a test fails if the two files differ.

## Deployment

| | Local (MVP) | Online (later) |
|---|---|---|
| Database | SQLite | PostgreSQL through the same SQLAlchemy models |
| Address | `127.0.0.1` | behind HTTPS |
| Sign-in | none | required before release |
| Repositories | user's disk | read-only mounts under allowed roots |

Without sign-in, the server refuses to listen on a public address unless the operator explicitly overrides this. The Docker image needs that override internally, and Compose publishes the port to `127.0.0.1` only.

## Proposed layout

```
backend/project_passport/   application code and migrations
backend/tests/
frontend/src/               interface
frontend/e2e/               Playwright tests
docs/
```

## Highest-risk assumptions

| Risk | Status | Response |
|---|---|---|
| Reading an unfamiliar repo can run code | Confirmed; covered by tests | Hardened reader and command allowlist |
| Files outside the repo leak through junctions | Confirmed on Windows; covered by tests | Own path check on every file |
| Redaction misses a secret | Cannot be fully removed | Exclude by name, redact by pattern, require preview before export |
| Framework detection is wrong | Expected at times | Show source and confidence |
| Users do not keep knowledge current | Untested | Make packages useful from scan data alone; show stale data |
| Docker setup | Build, start, add, scan and ZIP export pass in CI; daily use is untested | Keep the CI check; prefer the install in the README |
