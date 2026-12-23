# Working on Project Passport

Read `docs/SESSION_HANDOVER.md` first, then `docs/ARCHITECTURE.md` and `docs/DECISIONS.md`.

The MVP (0.1.0) is implemented. Commands are in `docs/TESTING.md`; limits are in `docs/KNOWN_ISSUES.md`.

## Rules that must not be broken

- Never write to a scanned repository.
- Start Git only in `git_reader.py`. Never call `git status` or a working-tree `git diff`; see `docs/SECURITY.md`.
- Read repository files only through `RepoFiles` in `paths.py`, which checks links and Windows junctions.
- The app must work with AI off and without a network.
- Label facts as verified, inferred, recorded or AI-generated. Never mix them.
- Put all user-facing text in both the English and Vietnamese translation files.
- Do not report a feature as complete, or a test as passing, without running it.
- Do not publish or push without the owner's explicit permission.

## End of each session

Update `CHANGELOG.md`, `docs/ROADMAP.md` and `docs/SESSION_HANDOVER.md` with exact test results, and update any document the change made untrue. Record new technical choices in `docs/DECISIONS.md`.
