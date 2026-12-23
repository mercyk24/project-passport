# Changelog

This project uses [semantic versioning](https://semver.org).

## 0.1.0 (unreleased)

First MVP. Used on Windows; on macOS and Linux only the automated tests have run. See [known issues](docs/KNOWN_ISSUES.md).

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
- Docker files, and a CI workflow for Windows, macOS, Linux and Docker.

### Fixed

Found by using the app on real projects before release:

- Files saved as UTF-16, which Windows PowerShell 5 writes when output is redirected, were stored as unreadable text.
- C++ projects without C sources had their `.h` files counted as C.
- xUnit v3, `react-router-dom` and Entity Framework Core were not recognised.
- README excerpts showed bold markers.
- Ollama silently dropped the start of long summary requests, including the app's instructions. The app now asks for enough room and reports text that is still too long.

### Security

- Git runs with settings that stop a repository's own config from starting programs. Commands that cannot be made safe are not used.
- Links, folders outside the repository and network paths are refused.
- Files that look like secrets are never opened, and likely secrets in text are hidden before storage and export.
- Files in an unknown encoding are skipped with a warning, because secrets in wrongly decoded text could be missed.
- Requests from other websites to the local server are blocked.
- Ollama cloud models and remote addresses need separate permission.
