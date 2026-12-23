# Session handover

Last updated: 2026-12-23. Code state: commit `1773137` on `master`. Later commits up to this update change documents only.

## Where the project stands

The MVP (0.1.0) is implemented and works on Windows. All 12 acceptance criteria in the [PRD](PRD.md#acceptance-criteria-and-proof) are met there. It is not released: nothing has been published or pushed, and there is no Git remote.

No code work is in progress.

## Start here next time

1. Read this page, then [KNOWN_ISSUES.md](KNOWN_ISSUES.md) and the next steps in the [roadmap](ROADMAP.md#next-before-publishing-010).
2. Start the app: `backend/.venv/Scripts/project-passport` (Windows) and open `http://localhost:8765`.
3. Run the tests before changing anything: see [TESTING.md](TESTING.md).

## Completed

- Research, requirements, architecture, security model, schema and API design.
- Backend: projects, read-only scanner, Git activity, knowledge records, documents, handover packages, optional Ollama adapter.
- Interface: all ten planned pages, in Vietnamese and English, light and dark.
- Docker, CI, issue templates, user guide and contributor documents. Docker and CI have not been run.

## Test results

Full run on 2026-12-23 at the commit above. Windows 11, Git 2.47.1, Node 24.15.0, Python 3.14.4.

| Check | Result |
|---|---|
| Backend tests | 119 passed, 1 skipped |
| Ruff lint and format | passed |
| Frontend type check and build | passed |
| Frontend unit tests | 13 passed |
| Browser tests in Edge | 9 passed |

Earlier the same day, not repeated in this run:

| Check | Result |
|---|---|
| Backend tests on Python 3.12.10, in a clean clone | 119 passed, 1 skipped |
| Clean install following the README, then add, scan and export | worked |
| Scan of 20,000 small files | 2.75 s |

The skipped test needs permission to create symbolic links. The same rule for folders is tested with Windows junctions. The offline criterion is checked by failing the browser tests if any request leaves the machine, not by disconnecting the network.

## Decisions the owner made

- MIT licence (D-001).
- The app never writes to a scanned repository (D-002).
- Call Git directly instead of using GitPython (D-003).

The reasons are in [DECISIONS.md](DECISIONS.md).

## Waiting for the owner

- Where to publish, and permission to push. CI cannot run before that.

## Environment notes

- Docker and Ollama are not installed on this machine.
- The project's Claude settings ask for confirmation before `npx`, so use the scripts in `package.json`.
