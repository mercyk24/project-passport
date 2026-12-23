# API design

The exact reference is the OpenAPI schema at `/api/v1/openapi.json`. A test checks that every path in it appears on this page.

Base path: `/api/v1`. JSON in and out. The API is for the bundled interface and local scripts.

## Conventions

- Errors: `{"error": {"code": "repo_not_git", "params": {}}}`. Codes are stable and are translated by the interface.
- Lists: `limit` (default 50, maximum 200) and `offset`; the response has `items` and `total`.
- `PATCH` changes only the fields sent.
- Document routes accept `language` (`en` or `vi`); it defaults to the interface language. Each language is a separate document.
- Unknown fields are rejected.
- Requests from other websites, and requests with an unknown `Host`, get 403.
- Status codes: 400 invalid path, 403 blocked by a security rule, 404 missing, 409 conflict, 422 invalid input, 503 Git or AI unavailable.

## Endpoints

| Method and path | Purpose |
|---|---|
| `GET /health` | Version, database and Git availability |
| `GET /dashboard` | Totals and recent work across projects |
| `GET, POST /projects` | List or create; list accepts `archived` and `q` |
| `GET, PATCH, DELETE /projects/{id}` | Read, edit or remove from the app |
| `POST /projects/{id}/archive` | Archive |
| `POST /projects/{id}/unarchive` | Restore |
| `PUT, DELETE /projects/{id}/repository` | Link or unlink a local path |
| `POST, GET /projects/{id}/scans` | Run a scan or list past scans |
| `GET /projects/{id}/scans/latest` | Snapshot and whether it is stale |
| `GET /projects/{id}/tree?path=` | One directory level from the snapshot |
| `GET /projects/{id}/git/commits` | Paged history; accepts `branch` |
| `GET /projects/{id}/git/summary` | Frequency, contributors and changed files |
| `GET /projects/{id}/git/branches` | Local branches |
| `GET /projects/{id}/documents` | All kinds and their state |
| `POST /projects/{id}/documents/{kind}/generate` | Generate; `replace_edits` is needed if generated text was edited |
| `GET, PUT /projects/{id}/documents/{kind}` | Read or save |
| `GET /projects/{id}/documents/{kind}/revisions` | Earlier versions |
| `GET /projects/{id}/documents/export` | Download one `kind`, or all as ZIP |
| `GET, POST /projects/{id}/{collection}` | `tasks`, `issues`, `decisions`, `notes`, `milestones` |
| `PATCH, DELETE /projects/{id}/{collection}/{item_id}` | Edit or delete one item |
| `POST /projects/{id}/handover/preview` | Build without saving; returns text and redaction count |
| `POST /projects/{id}/handover/export` | Download as `markdown` or `zip` |
| `GET /projects/{id}/handover/exports` | Earlier exports (details only) |
| `GET, PATCH /settings` | Language, theme and AI settings |
| `GET /ai/status` | Disabled, unavailable or ready, with models marked local or cloud |
| `POST /projects/{id}/ai/prompt` | The exact text a summary request would send |
| `POST /projects/{id}/ai/summary` | Send the reviewed text; returns a labelled draft without saving it |

## Main error codes

`path_not_found`, `path_not_directory`, `path_not_accessible`, `path_not_allowed`, `path_not_absolute`, `repo_not_git`, `repo_not_linked`, `repo_already_added`, `repo_unsafe_ownership`, `repo_corrupt`, `repo_missing`, `git_not_installed`, `git_timeout`, `scan_required`, `document_has_edits`, `ai_disabled`, `ai_unavailable`, `ai_model_missing`, `ai_remote_not_allowed`.

## `context.json`

Top-level keys: `format`, `format_version`, `generation_method`, `notice`, `metadata`, `readme`, `runtimes`, `languages`, `tests`, `documents`, `activity`, `generated_at`, `language`, `project`, `source` (commit, branch, scan time, stale), `stack`, `directories`, `commands`, `progress`, `tasks`, `issues`, `decisions`, `notes`, `milestones`, `next_actions`. Entries in `stack`, `runtimes`, `commands`, `tests` and `directories` carry `confidence`; most also name their source. `notes` and `activity` are left out if the user excludes them.
