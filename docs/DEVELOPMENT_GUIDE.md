# Development guide

## Set up

Follow the install steps in the [README](../README.md#install), but install the development tools too:

```sh
backend/.venv/bin/python -m pip install -e "./backend[dev]"
```

On Windows, use `backend/.venv/Scripts/python`.

## Run while developing

1. Start the server: `python -m project_passport --no-browser` with the environment's Python. Set `PASSPORT_DATA_DIR` to a test folder to keep your own data apart.
2. In `frontend`, run `npm run dev` and open `http://localhost:5173`.

The interface reloads by itself. Restart the server after Python changes.

## Where things are

| Path | Contents |
|---|---|
| `backend/project_passport/git_reader.py` | The only code that starts Git |
| `paths.py`, `secrets.py`, `request_guard.py` | Path rules, secret rules, protection from other websites |
| `scanner.py`, `detection.py` | Snapshot and detection rules |
| `activity.py` | Commits, branches, statistics |
| `documents.py`, `handover.py` | Markdown and packages |
| `services.py` | Work that joins the database and the repository |
| `api/` | Routes |
| `locales/` | Text of generated documents |
| `frontend/src/pages`, `components`, `lib` | Interface |

## Common changes

- **Detect another framework:** add it to the table for its package manager in `detection.py`.
- **Change the database:** edit `models.py`, then create a migration. `test_migrations_match_the_models` fails until they agree. Create one with Alembic's `command.revision(..., autogenerate=True)` on a connection to a migrated database, as `db.py` does for upgrades, and review the result.
- **Add text:** add the key to both files in `frontend/src/locales`, or in `backend/project_passport/locales` for generated documents.
- **Add an error:** raise `AppError("code", status)` and add `errors.code` to both interface languages. A test checks this.
- **Change the snapshot format:** increase `SNAPSHOT_VERSION`.

## Build a self-contained package

Copy `frontend/dist` to `backend/project_passport/static`, then build the wheel. The Dockerfile does the same.

Do not publish the wheel or the image yet. They contain bundled JavaScript but not the licence texts of the packages in it, which those licences require. Releases are source only for now.

## Environment variables

`PASSPORT_DATA_DIR`, `PASSPORT_ALLOWED_ROOTS`, `PASSPORT_MAX_FILES`, `PASSPORT_HOST` and `PASSPORT_PORT` are described in [.env.example](../.env.example) or by their names. Also:

- `PASSPORT_ALLOWED_HOSTS`: extra host names the server accepts, separated by commas.
- `PASSPORT_ALLOW_REMOTE_BIND=1`: allow a public address. There is no sign-in, so use it only behind another access control.
- `PASSPORT_DATABASE_URL`: another SQLAlchemy database. PostgreSQL is untested.
