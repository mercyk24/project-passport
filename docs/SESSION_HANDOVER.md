# Session handover

Last updated: 2026-12-23. Code state: commit `fddf500` on `master`. Later commits up to this update change only documents and the CI workflow.

## Where the project stands

The MVP (0.1.0) is implemented and works on Windows. All 12 acceptance criteria in the [PRD](PRD.md#acceptance-criteria-and-proof) are met there. It is not released. The code is in a private GitHub repository, `mercyk24/project-passport`; `master` was first pushed on 2026-12-23.

No code work is in progress. The remaining steps before release all need something from the owner; see [below](#waiting-for-the-owner).

## Start here next time

1. Read this page, then [KNOWN_ISSUES.md](KNOWN_ISSUES.md) and the next steps in the [roadmap](ROADMAP.md#next-before-publishing-010).
2. Start the app: `backend/.venv/Scripts/project-passport` (Windows) and open `http://localhost:8765`.
3. Run the tests before changing anything: see [TESTING.md](TESTING.md).

## Completed

- Research, requirements, architecture, security model, schema and API design.
- Backend: projects, read-only scanner, Git activity, knowledge records, documents, handover packages, optional Ollama adapter.
- Interface: all ten planned pages, in Vietnamese and English, light and dark.
- Docker, CI, issue templates, user guide and contributor documents. CI has run; Docker is tested only there.

## Test results

Full run on 2026-12-23 with the code state above. Windows 11, Git 2.47.1, Node 24.15.0, Python 3.14.4.

| Check | Result |
|---|---|
| Backend tests | 127 passed, 1 skipped |
| Ruff lint and format | passed |
| Frontend type check and build | passed |
| Frontend unit tests | 13 passed |
| Browser tests in Edge | 9 passed |

CI on GitHub, for commit `922121f`, which has the same application code. The owner reported that the run passed, as did the earlier one on `fddf500`; the session that wrote this page could not open the private repository's results.

The history was rewritten later that day to replace the author email. Files, dates and messages did not change, but every commit ID did. GitHub shows those two runs under the old IDs: `5d0abdf` for `922121f`, and `04d4d65` for `fddf500`.

| Job | Checks |
|---|---|
| Backend | Ruff and tests on Windows, macOS and Linux, with Python 3.12 and 3.14 |
| Frontend | Build, unit tests and browser tests in Chrome on Linux |
| Docker | Build, start, add and scan a repository, then export a Vietnamese ZIP handover and check its contents. The export check is new in `922121f` |

Earlier the same day, before the scan fixes and not repeated since:

| Check | Result |
|---|---|
| Backend tests on Python 3.12.10, in a clean clone | 119 passed, 1 skipped |
| Clean install following the README, then add, scan and export | worked |
| Scan of 20,000 small files | 2.75 s |

The skipped test needs permission to create symbolic links. The same rule for folders is tested with Windows junctions. The offline criterion is checked by failing the browser tests if any request leaves the machine, not by disconnecting the network.

## Real-project trial

Done on 2026-12-23 with a temporary database. Seven repositories were added, scanned, documented and exported in both languages: JavaScript, React Native with Python, Java, C# with React, two in C++, and a tutorial with only a README.

- No request failed on a repository Git could open. File sizes and times in every scanned folder were the same before and after.
- Git refused three of the folders because another Windows account owns them. The app reported this correctly on the one that was tried in place. All three were then tested as temporary copies.
- One project was also checked in the browser: overview, files, Git activity and handover.
- Problems found are fixed, with tests, or listed in [KNOWN_ISSUES.md](KNOWN_ISSUES.md). The [changelog](../CHANGELOG.md) lists the fixes.
- Not tried: recording real tasks and decisions over several days of work.

## Decisions the owner made

- MIT licence (D-001).
- The app never writes to a scanned repository (D-002).
- Call Git directly instead of using GitPython (D-003).

The reasons are in [DECISIONS.md](DECISIONS.md).

## Waiting for the owner

- When to make the repository public and release 0.1.0.
- Permission for each further push.
- Ollama with a local model, to try real AI summaries.
- A review of D-016 and D-017 in [DECISIONS.md](DECISIONS.md).

## Environment notes

- Docker and Ollama are not installed on this machine.
- The project's Claude settings ask for confirmation before `npx`, so use the scripts in `package.json`.
