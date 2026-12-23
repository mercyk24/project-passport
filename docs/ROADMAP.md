# Roadmap

Each stage ends only when its tests have been run and the result recorded.

| Stage | Scope | Done when | Status |
|---|---|---|---|
| 0 | Research and experiments | Report written with sources | Done |
| 1 | Requirements, architecture, schema, API and security design | Owner approves | Done |
| 2a | App skeleton, database, migrations, request protection, hardened Git reader, path guard | Malicious-repository tests pass on Windows | Done |
| 2b | Projects, scanner, Git activity | Results match fixture repositories | Done |
| 2c | Tasks, issues, decisions, notes, milestones | API tests pass | Done |
| 2d | Documents and handover export | User text survives regeneration; planted secrets never appear | Done |
| 2e | Bilingual interface | Every must-have story works in the browser | Done |
| 2f | Optional Ollama adapter | Works against a fake server; app is unaffected when off | Done |
| 3 | End-to-end and edge-case tests | All acceptance criteria have recorded proof | Done on Windows |
| 4 | Security, accessibility and performance review | No open critical or high issue | Done; limits in KNOWN_ISSUES |
| 5 | Docker, CI, install guide, contribution files | Clean install verified | Clean install verified on Windows; Docker and CI not run |

Security comes first in 2a because every later feature depends on it. The handover engine comes before the interface so the main value is proven early.

## Checks this machine cannot complete

- **Docker:** not installed here.
- **Ollama:** not installed here; only a fake server can be used.
- **macOS and Linux:** need CI, which needs a remote repository and the owner's permission to publish.

## Before publishing 0.1.0

1. Build and run the Docker image.
2. Run CI on Windows, macOS and Linux.
3. Try AI summaries with a real Ollama model.
4. Owner decides where to publish and enables private vulnerability reports.

## After the MVP

1. Try handover packages on real projects with at least two assistants and compare against a hand-written note.
2. Screen for earlier document versions, and a folder picker.
3. MCP server for direct access by assistants.
4. Writing documents into a repository after explicit approval.
5. PostgreSQL support with tests.
6. Accounts and multi-user mode.
