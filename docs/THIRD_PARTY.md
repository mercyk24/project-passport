# Third-party software

Checked on 2026-12-23 from package metadata. No third-party images, fonts or copied source files are included. Interface components follow the shadcn/ui style but were written for this project.

## Runtime

| Package | Licence |
|---|---|
| FastAPI, Pydantic, SQLAlchemy, Alembic | MIT |
| Uvicorn, HTTPX, Starlette | BSD-3-Clause |
| React, React Router, TanStack Query, i18next, react-i18next, react-markdown, remark-gfm, clsx, tailwind-merge | MIT |
| lucide-react (icons) | ISC |
| psycopg (optional) | LGPL-3.0-only |

Packages they bring in use MIT, BSD, Apache-2.0, ISC, PSF-2.0 or, for `certifi`, MPL-2.0.

## Development only

Vite, Vitest, Tailwind CSS, Testing Library, jsdom, pytest and Ruff use MIT. TypeScript and Playwright use Apache-2.0. `@axe-core/playwright` and some indirect build tools use MPL-2.0. Its terms apply to changed copies of those files, and none are changed or shipped here.

To list exact versions, use `pip list` and `frontend/package-lock.json`.
