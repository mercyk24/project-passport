# Technical decisions

All decisions date from 2026-12-23. The owner **approved** D-001 to D-015 the same day.

## Confirmed by the owner

### D-001: MIT licence
**Proposal:** MIT. It is short, widely understood and allows easy reuse. The backend and frontend packages checked so far use MIT, BSD, Apache-2.0 or ISC licences.
**Alternatives:** Apache-2.0 adds an explicit patent grant. AGPL-3.0 makes people who host modified versions share their changes, but some companies avoid it.
**Result:** approved; see [LICENSE](../LICENSE).

### D-002: The app never writes to a repository
**Proposal:** documents are downloaded, not written into the user's repository. "Read-only" is then a simple promise that tests can prove.
**Cost:** the user copies files into place by hand. Writing after explicit approval can be added later.

### D-003: Hardened Git command line instead of GitPython
**This changes the requested stack.** The app must open unfamiliar repositories safely, which requires fixed flags on every Git call. Our tests showed that ordinary commands run programs set in the repository's own config. GitPython also starts the Git program, but adds a layer that has had several code-execution advisories.
**Cost:** we write and test a small output parser.
**Alternative:** GitPython pinned to a patched version, calling only its raw command interface. That gives little benefit over calling Git directly.

## Architecture

### D-004: One process, one local address
FastAPI serves the built interface. Users start one command, and there is no cross-origin setup.

### D-005: Scan with Git's own file list
`git ls-files` gives exact `.gitignore` behaviour. The cost is that a project folder must be a Git repository to be scanned. Projects without a repository can still hold tasks and decisions.

### D-006: Generate from stored snapshots
Output is repeatable and tied to a commit. The cost is that it can be out of date, so the interface shows when HEAD has moved.

### D-007: Marked sections protect user text
Regeneration replaces only the text between markers. Simpler alternatives either overwrite the user's work or can never refresh.

### D-008: No uncommitted-changes view
`git status` can run repository-defined filters even with hardened settings. We accept the missing feature.

### D-009: No accounts in the MVP
The server listens only on the local machine. Accounts must come before any public deployment.

### D-010: SQLite first, PostgreSQL-compatible
Models avoid SQLite-only features. PostgreSQL is not claimed as supported until tests run against it.

### D-011: Treat Ollama cloud models as external
They are reached through the local address but process data remotely, so they need separate permission.

## Tooling

### D-012: Add UI components as source
shadcn/ui components are copied into the project by design, so we can add them by hand and avoid its command-line installer.

### D-013: Test with an installed browser
Playwright can drive the Edge or Chrome already on this machine, with no separate browser download.

### D-014: Use the browser's dialog element
It provides the focus trap, Escape and an inert background. A library for this would add inline styles and another dependency.

### D-015: The app does not serve interactive API docs
FastAPI's page loads scripts from another server. The OpenAPI schema itself is available at `/api/v1/openapi.json`.

## Added after the first approval

These were made while fixing problems found on real projects. The owner has not reviewed them yet.

### D-016: Skip text in an unknown encoding
Only UTF-8 and marked UTF-16 are read. Guessing other encodings could produce text in which secrets are not recognised. The cost is a missing README or manifest, which the scan reports.

### D-017: Decide the language of `.h` files per project
They count as C++ only if the project has C++ sources and no C sources. Looking inside each header would mean opening source files, which the scanner does not do.

### D-018: Ask Ollama for enough context, and refuse to cut text
Ollama used 4096 tokens here and silently dropped the start of longer text. The app now requests room based on text length (at least 4096 tokens, otherwise half the character count plus 1024) and turns off cutting. The cost is more memory and time for long text, and an error when the model cannot take it.
