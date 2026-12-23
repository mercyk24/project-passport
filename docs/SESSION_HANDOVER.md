# Session handover

Last updated: 2026-12-23. Code state: commit `91ccec9` on `master`. Later commits up to this update change only documents. The 0.1.0 release is prepared but not tagged or published.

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
| Backend tests | 128 passed, 1 skipped |
| Ruff lint and format | passed |
| Frontend type check and build | passed |
| Frontend unit tests | 13 passed |
| Browser tests in Edge | 9 passed |

CI on GitHub, for the same commit. The owner reported that the run passed, as did earlier ones on `922121f` and `fddf500`; the session that wrote this page could not open the private repository's results.

The history was rewritten later that day to replace the author email. Files, dates and messages did not change, but every commit ID did. GitHub shows those two earlier runs under the old IDs: `5d0abdf` for `922121f`, and `04d4d65` for `fddf500`.

| Job | Checks |
|---|---|
| Backend | Ruff and tests on Windows, macOS and Linux, with Python 3.12 and 3.14 |
| Frontend | Build, unit tests and browser tests in Chrome on Linux |
| Docker | Build, start, add and scan a repository, then export a Vietnamese ZIP handover and check its contents. The export check is new in `922121f` |

Release check on commit `91ccec9`, from a clean clone, in new Python environments:

| Install | Result |
|---|---|
| From source, with the README's commands, Python 3.12.10 | Started; add, scan and ZIP export in both languages worked |
| From a built wheel, Python 3.14.4 | Same |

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

## Ollama trial

Done on 2026-12-23 with Ollama 0.40.25 and `gemma3:1b` on this machine (7.7 GB memory, no GPU used), a temporary database and this repository as the project.

| Case | Result |
|---|---|
| Vietnamese summary, 5,989 characters | 41 s. Readable, but called the app AI-based and had one garbled phrase |
| English summary, 5,788 characters | 45 s. Mostly right, but listed PostgreSQL as in use. The scan reports its optional driver |
| Project with 100 tasks, 23,936 characters | 122 s, all 6,269 tokens read. Ignored the 200-word limit and called PostgreSQL the metadata database |
| 100,000 characters | Refused with a clear error, as intended |

- The app contacted only `127.0.0.1`, and labelled every answer as AI.
- Before the fix, a 24,807-character text lost its beginning without any warning.
- The calls went through the app's API. A real summary was not requested from the browser.
- Not tried: larger models, a GPU, macOS or Linux.
- With Ollama running, a browser test that expects a missing server took longer than its 5 s limit, so that limit is now 15 s.

## Decisions the owner made

- MIT licence (D-001).
- The app never writes to a scanned repository (D-002).
- Call Git directly instead of using GitPython (D-003).

The reasons are in [DECISIONS.md](DECISIONS.md).

## Waiting for the owner

- When to make the repository public and release 0.1.0: push, tag `v0.1.0`, then create the GitHub release. If the tag is made on another day, change the date in the changelog. The old commits with the school email may still open on GitHub for someone who knows their IDs; only recreating the repository before publishing removes them for certain.
- Permission for each further push.
- A review of D-016 to D-018 in [DECISIONS.md](DECISIONS.md).

## Environment notes

- Docker is not installed on this machine. Ollama 0.40.25 with `gemma3:1b` is.
- The project's Claude settings ask for confirmation before `npx`, so use the scripts in `package.json`.
