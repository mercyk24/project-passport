# Changelog

This project uses [semantic versioning](https://semver.org).

## 0.1.0 (unreleased)

First MVP. Tested on Windows only; see [known issues](docs/KNOWN_ISSUES.md).

### Added

- Add, edit, archive and remove projects linked to local Git repositories.
- Read-only scanner for languages, tools, commands, folders, documents and tests, with a source for each fact.
- Warning when the repository has moved on since the last scan.
- Git activity: history, branches, weekly commits, contributors and most changed files.
- Tasks, bugs, known issues, milestones, technical decisions and notes.
- Eight generated Markdown documents that keep the text you add around the generated part.
- Handover packages as Markdown or ZIP, including a machine-readable `context.json`.
- Vietnamese and English interface and documents. Light and dark themes.
- Optional AI summaries through Ollama, off by default.
- Docker files and a CI workflow, not yet run.

### Security

- Git runs with settings that stop a repository's own config from starting programs. Commands that cannot be made safe are not used.
- Links, folders outside the repository and network paths are refused.
- Files that look like secrets are never opened, and likely secrets in text are hidden before storage and export.
- Requests from other websites to the local server are blocked.
- Ollama cloud models and remote addresses need separate permission.
