# Project Passport

[Tiếng Việt](README.vi.md)

Project Passport keeps a software project's facts, tasks and decisions in one place on your computer, and exports them as a handover package that any person or AI assistant can read.

- **Reads your Git repository and never changes it.** No source code is stored.
- **Shows where each statement comes from:** verified in a file, inferred, recorded by you, or AI-generated.
- **Warns when facts are out of date** because new commits exist.
- **Works offline,** with no account. AI is optional and off by default.
- **Vietnamese and English,** including generated documents.

Version 0.1.0 is the first MVP. See [known issues](docs/KNOWN_ISSUES.md) for its limits.

## Install

You need Python 3.12 or later, Node.js 24 and Git 2.45 or later. Run these from the project folder.

Windows (PowerShell):

```powershell
npm --prefix frontend ci
npm --prefix frontend run build
python -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -e ./backend
```

macOS and Linux:

```sh
npm --prefix frontend ci
npm --prefix frontend run build
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -e ./backend
```

## Start

```powershell
backend/.venv/Scripts/project-passport
```

On macOS and Linux, run `backend/.venv/bin/project-passport`. Your browser opens at `http://localhost:8765`. Choose **Add project** and enter the full path of a repository. The [user guide](docs/USER_GUIDE.md) explains the rest.

Your data is in `.project-passport` in your home folder. Copy that folder, with the app stopped, to back it up.

### Docker

Copy `.env.example` to `.env`, set `PASSPORT_REPOS` to the folder that holds your repositories, then run `docker compose up --build`. In the app, enter paths as the container sees them, for example `/repos/my-app`.

CI builds the image, then adds and scans a repository in it. Exporting from the container has not been tried; see [known issues](docs/KNOWN_ISSUES.md).

## Documentation

| For | Read |
|---|---|
| Users | [User guide](docs/USER_GUIDE.md), [Known issues](docs/KNOWN_ISSUES.md) |
| Contributors | [Contributing](CONTRIBUTING.md), [Development guide](docs/DEVELOPMENT_GUIDE.md), [Testing](docs/TESTING.md) |
| Design | [Architecture](docs/ARCHITECTURE.md), [Decisions](docs/DECISIONS.md), [Security model](docs/SECURITY.md), [Database](docs/DATABASE_SCHEMA.md), [API](docs/API_REFERENCE.md) |
| Planning | [Requirements](docs/PRD.md), [Research](docs/RESEARCH.md), [Roadmap](docs/ROADMAP.md), [Changelog](CHANGELOG.md) |

## Licence

[MIT](LICENSE). Dependencies are listed in [THIRD_PARTY.md](docs/THIRD_PARTY.md).
