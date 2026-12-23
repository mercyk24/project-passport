# Database schema

Status: implemented in 0.1.0. `models.py` and the Alembic migrations are the source of truth, and a test keeps them equal.

## Conventions

- Integer primary keys named `id`; `created_at` and `updated_at` in UTC on user-editable tables.
- Allowed values are text columns with `CHECK` constraints, which behave the same in SQLite and PostgreSQL.
- Foreign keys are enforced (SQLite needs this turned on for each connection).
- Removing a project deletes its rows here. It never deletes files on disk.

```mermaid
erDiagram
  projects ||--o| repositories : has
  repositories ||--o{ scans : has
  projects ||--o{ documents : has
  documents ||--o{ document_revisions : keeps
  projects ||--o{ milestones : has
  projects ||--o{ tasks : has
  milestones |o--o{ tasks : groups
  projects ||--o{ issues : has
  projects ||--o{ decisions : has
  projects ||--o{ notes : has
  projects ||--o{ handover_exports : logs
```

## Tables

| Table | Main columns | Indexes and rules |
|---|---|---|
| `projects` | name, description, status (`planning`, `active`, `paused`, `completed`), current_focus, archived_at | index on archived_at |
| `repositories` | project_id, root_path, path_key | unique project_id; unique path_key |
| `scans` | repository_id, status (`completed`, `incomplete`, `failed`), started_at, finished_at, head_commit, branch, file_count, excluded_count, total_bytes, snapshot (JSON), snapshot_version, error_code | index (repository_id, started_at) |
| `documents` | project_id, kind, language, content, generated_hash, generation_method, scan_id, generated_at, updated_at | unique (project_id, kind, language) |
| `document_revisions` | document_id, content, reason (`regenerated`, `edited`), created_at | index (document_id, created_at) |
| `milestones` | project_id, title, description, due_date, status (`open`, `completed`) | index project_id |
| `tasks` | project_id, milestone_id, title, description, status (`todo`, `in_progress`, `done`), priority (`low`, `medium`, `high`) | index (project_id, status) |
| `issues` | project_id, kind (`bug`, `known_issue`), title, description, workaround, status (`open`, `in_progress`, `resolved`), severity (`low`, `medium`, `high`, `critical`) | index (project_id, status) |
| `decisions` | project_id, title, context, decision, consequences, status (`proposed`, `accepted`, `rejected`, `superseded`), decided_on, superseded_by_id | index (project_id, status) |
| `notes` | project_id, title, body, origin (`user`, `ai`) | index project_id |
| `settings` | key (primary key), value (JSON) | |
| `handover_exports` | project_id, scan_id, format (`markdown`, `zip`), language, head_commit, content_hash, size_bytes, redaction_count, created_at | index (project_id, created_at) |

Deleting a milestone or scan sets references to it to null. A task's milestone must belong to the same project; the service layer checks this.

## Design choices

- **Snapshot as JSON.** It is written once, read whole and never edited in part. Separate rows per file would add many writes with no MVP query that needs them. `snapshot_version` allows format changes.
- **`path_key`** is the normalized path (case-folded on Windows), so one folder cannot be added twice with different letter case.
- **One repository per project** in the MVP. Dropping one unique constraint allows more later.
- **Bugs and known issues share a table** because they differ only by `kind`.
- **Exports are logged, not stored.** The hash and metadata are enough, and this avoids extra copies of private context.
- **Retention:** the latest 20 scans per repository and 20 revisions per document. Scans used by a document are kept.

## Not stored

Source code, contents of excluded files, contributor emails, passwords and API keys.

## Failure handling

At startup the app runs a quick integrity check and pending migrations. It copies the SQLite file before migrating. If the database is damaged, it stops with a clear message and leaves the file untouched.
