# Session handover

## State on 2026-12-23

The owner approved the architecture, the MIT licence and the direct use of Git. The MVP (0.1.0) is implemented and works on Windows. Nothing has been published or pushed.

## Test results

Run on Windows 11 with Git 2.47.1 and Node 24.15.0.

| Check | Result |
|---|---|
| Backend, Python 3.14.4 | 119 passed, 1 skipped |
| Backend, Python 3.12.10, clean clone | 119 passed, 1 skipped |
| Ruff lint and format | passed |
| Frontend type check and build | passed |
| Frontend unit tests | 13 passed |
| Browser tests in Edge | 9 passed |
| Clean install following the README, then add, scan and export | worked |
| Scan of 20,000 small files | 2.75 s |

The skipped test needs permission to create symbolic links. The same rule for folders is tested with Windows junctions.

## Acceptance criteria

All 12 criteria in the [PRD](PRD.md#acceptance-criteria-and-proof) are met on Windows. Criterion 9 (offline) is checked by failing the browser tests if any request leaves the machine, not by disconnecting the network.

## Not verified

Docker, the CI workflow, a real Ollama, PostgreSQL, macOS and Linux. See [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

## Problems found and fixed while testing

- Choosing Edit while a document was regenerating lost the draft. Changes now stay pending until the new data has loaded.
- Git metadata could name a network share. Known settings are now refused.
- Some manifest patterns could be slow on hostile files. They no longer match across lines, and a test limits the time.
- A password already hidden in a URL was counted again.

## Next steps

1. Use the app on real projects and note what is missing.
2. Follow "Before publishing 0.1.0" in the [roadmap](ROADMAP.md).

## Environment notes

Docker and Ollama are missing on this machine. The project's Claude settings ask for confirmation before `npx`, so use the scripts in `package.json`.
