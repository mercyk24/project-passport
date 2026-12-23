# Roadmap

Last updated: 2026-12-23. A stage is done only when its tests have been run and the result recorded in [SESSION_HANDOVER.md](SESSION_HANDOVER.md).

## Done

| Stage | Scope | Evidence |
|---|---|---|
| 0 | Research and experiments | [RESEARCH.md](RESEARCH.md) |
| 1 | Requirements, architecture, schema, API and security design | Approved by the owner |
| 2a | Database, migrations, request protection, hardened Git reader, path rules | Hostile-repository tests |
| 2b | Projects, scanner, Git activity | Results match fixture repositories |
| 2c | Tasks, issues, decisions, notes, milestones | API tests |
| 2d | Documents and handover export | User text survives regeneration; planted secrets never appear |
| 2e | Bilingual interface | Browser tests |
| 2f | Optional Ollama adapter | Tests against a fake server |
| 3 | End-to-end and edge-case tests | All pass on Windows |
| 4 | Security, accessibility and performance review | No known critical or high issue open |

## Done for 0.1.0

Stage 5 is done: 0.1.0 was published on 2026-12-23.

| Step | Needs | Done when | Status |
|---|---|---|---|
| Use the app on real projects | The owner's repositories | Problems found are fixed or listed in known issues | Done 2026-12-23 on seven repositories; see [SESSION_HANDOVER.md](SESSION_HANDOVER.md#real-project-trial) |
| Build and run Docker | A machine with Docker, or CI | A mounted repository can be added, scanned and exported | Done 2026-12-23 in CI on commit `922121f` |
| Run CI | A remote repository and permission to push | Windows, macOS and Linux jobs pass | Done 2026-12-23, most recently on commit `712f502`, the released one |
| Try AI summaries | Ollama and a local model | A Vietnamese and an English summary are created | Done 2026-12-23 with `gemma3:1b`; see [SESSION_HANDOVER.md](SESSION_HANDOVER.md#ollama-trial) |
| Prepare the 0.1.0 release files | Nothing | A clean install works; the changelog has a date; release notes are drafted | Done 2026-12-23. Source only, see [DEVELOPMENT_GUIDE.md](DEVELOPMENT_GUIDE.md#build-a-self-contained-package) |
| Publish 0.1.0 | The owner's permission | The repository is public, tagged `v0.1.0`, with a GitHub release | Done 2026-12-23 |
| Open private vulnerability reports | The published repository | The link in `SECURITY.md` works | Done 2026-12-23: reporting is on. No test report was sent |

## After 0.1.0

This is the next work, in proposed order. None is started.

1. Compare handover packages with hand-written notes, using at least two AI assistants. This tests the main product assumption, so its result may change the order below.
2. Screen for earlier document versions.
3. Folder picker.
4. MCP server, so assistants can read the context directly.
5. Writing documents into a repository after explicit approval.
6. PostgreSQL support with tests.
7. Accounts and multi-user mode. Required before any public deployment.
8. A ready-made package that includes third-party licence texts, so users do not need Node.js.
