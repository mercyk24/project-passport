# Working on Project Passport

Read `docs/SESSION_HANDOVER.md` first, then `docs/ARCHITECTURE.md` and `docs/DECISIONS.md`.

**Current gate:** planning only. Do not start the MVP until the owner has reviewed the architecture and asks for it.

## Rules that must not be broken

- Never write to a scanned repository.
- Start Git only through the hardened reader. Never call `git status` or a working-tree `git diff`; see `docs/SECURITY.md`.
- Check every path for links and Windows junctions, and confirm it resolves inside the repository root.
- The app must work with AI off and without a network.
- Label facts as verified, inferred, recorded or AI-generated. Never mix them.
- Put all user-facing text in both the English and Vietnamese translation files.
- Do not report a feature as complete, or a test as passing, without running it.
- Do not publish or push without the owner's explicit permission.

## End of each session

Update `docs/ROADMAP.md` and `docs/SESSION_HANDOVER.md` with exact test results, and update any document the change made untrue. Record new technical choices in `docs/DECISIONS.md`.
