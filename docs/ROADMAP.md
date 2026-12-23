# Roadmap

Each stage ends only when its tests have been run and the result recorded.

| Stage | Scope | Done when | Status |
|---|---|---|---|
| 0 | Research and experiments | Report written with sources | Done |
| 1 | Requirements, architecture, schema, API and security design | Owner approves | Written, awaiting approval |
| 2a | App skeleton, database, migrations, request protection, hardened Git reader, path guard | Malicious-repository tests pass on Windows | Not started |
| 2b | Projects, scanner, Git activity | Results match fixture repositories | Not started |
| 2c | Tasks, issues, decisions, notes, milestones | API tests pass | Not started |
| 2d | Documents and handover export | User text survives regeneration; planted secrets never appear | Not started |
| 2e | Bilingual interface | Every must-have story works in the browser | Not started |
| 2f | Optional Ollama adapter | Works against a fake server; app is unaffected when off | Not started |
| 3 | End-to-end and edge-case tests | All acceptance criteria have recorded proof | Not started |
| 4 | Security, accessibility and performance review | No open critical or high issue | Not started |
| 5 | Docker, CI, install guide, contribution files | Clean install verified | Not started |

Security comes first in 2a because every later feature depends on it. The handover engine comes before the interface so the main value is proven early.

## Checks this machine cannot complete

- **Docker:** not installed here.
- **Ollama:** not installed here; only a fake server can be used.
- **macOS and Linux:** need CI, which needs a remote repository and the owner's permission to publish.

## After the MVP

1. Try handover packages on real projects with at least two assistants and compare against a hand-written note.
2. MCP server for direct access by assistants.
3. Writing documents into a repository after explicit approval.
4. PostgreSQL support with tests.
5. Accounts and multi-user mode.
