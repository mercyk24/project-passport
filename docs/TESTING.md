# Testing

## Run the tests

In `backend`, with the environment's Python:

```sh
python -m pytest
ruff check .
ruff format --check .
```

In `frontend`:

```sh
npm run build
npm test
npm run e2e
```

`npm run e2e` starts the real server with a temporary database and needs a built interface. It uses the installed Edge on Windows and Chrome elsewhere. Set `PASSPORT_BROWSER` to `chrome` or `msedge` to choose. Set `PASSPORT_SHOTS` to a folder to save screenshots.

## What is covered

| File | Purpose |
|---|---|
| `test_untrusted_repo.py` | Hostile repositories: programs in Git config, links, redirected folders, network paths, damage, slow input |
| `test_scan_and_activity.py` | Scan facts, file encodings, planted secrets, history compared with Git, redaction |
| `test_api.py` | Every feature over HTTP, request protection, AI against a fake server, damaged data, migrations |
| `translations.test.ts` | Key and placeholder parity, missing keys, error codes, untranslated text |
| `app.test.tsx` | Main interface behaviour, unsafe Markdown |
| `passport.spec.ts` | Whole journeys in a browser, no outside requests, accessibility rules, phone width |

`test_attack_fixture_is_real` proves that ordinary Git would run the planted program. Without it, the hostile-repository test could pass for the wrong reason.

## Not covered

- PostgreSQL, and a running Ollama. The automated tests use a fake Ollama; the real one was tried by hand.
- Docker beyond build, start, add, scan and a ZIP export, which CI checks.
- The interface in a browser on macOS. CI runs the browser tests on Linux only.
- Screen readers. Automated accessibility rules find only part of the problems.
- Reading a linked file is skipped on Windows accounts that may not create symbolic links. Linked folders are tested.

The latest results are in [SESSION_HANDOVER.md](SESSION_HANDOVER.md).
