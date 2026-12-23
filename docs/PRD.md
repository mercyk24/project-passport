# Product requirements

Status: approved on 2026-12-23. The MVP is implemented; what remains unverified is in [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

## Problem and goal

Project context is scattered across code, commits, notes and AI chats, and is lost when a developer changes assistant or returns after a break. Project Passport keeps it in one local place and exports it as a package that a person or any AI assistant can read.

**Main outcome:** a developer can go from "I have a repository" to "I have a trustworthy handover package" without an account, network access or AI.

## Users

| User | Main need |
|---|---|
| Developer using several AI assistants | Move context without explaining it again |
| Individual developer or student | Return to a project and know where it stands |
| Open-source maintainer | Explain structure, decisions and known issues to newcomers |
| Small team | Share a snapshot as files (shared accounts are not in the MVP) |

## User stories

| ID | As a developer I can... | Accepted when |
|---|---|---|
| US-1 | add a local Git repository by path | bad, missing, non-Git and duplicate paths each give a clear, translated error |
| US-2 | scan it safely | languages, frameworks, docs, tests and key directories appear with sources; the repository is unchanged |
| US-3 | explore the scanned structure | ignored and sensitive files are absent, and the number excluded is shown |
| US-4 | see Git activity | commits, frequency, contributors, branches and changed files match `git` output |
| US-5 | manage tasks, issues, decisions, notes and milestones | each can be created, edited, filtered and deleted |
| US-6 | generate, preview, edit and export documents | facts are labelled; my own text survives regeneration |
| US-7 | export a handover package | Markdown and ZIP open without this app and state their commit and date |
| US-8 | use Vietnamese or English | switching is immediate, and generated documents follow the chosen language |
| US-9 | ignore AI completely | every other feature works with AI off, which is the default |
| US-10 | archive or remove a project | my repository files are never touched |

## Priorities

**Must (MVP):** US-1 to US-8 and US-10; AI off by default; light and dark themes; responsive, keyboard-accessible pages.

**Should (included in the MVP):** Ollama detection, model selection and one clearly labelled AI summary (US-9).

**Later:** accounts and multi-user mode, PostgreSQL deployment, an MCP server so assistants can read context directly, GitHub issue import, folder picker, writing documents into the repository after approval.

**Not planned:** chat with your code, telemetry, required cloud services, paid AI APIs.

## Quality requirements

- **Offline:** no runtime request leaves the machine; fonts and icons are bundled.
- **Read-only:** scans never change repository files, including `.git/index`.
- **Performance target:** scan 20,000 files in under 10 seconds on a typical laptop. Larger repositories hit a stated limit instead of hanging.
- **Accessibility target:** WCAG 2.2 AA for main flows.
- **Platforms:** Windows, macOS and Linux; Python 3.12 or later; Git 2.45 or later.

## Acceptance criteria and proof

| # | Criterion | Proof |
|---|---|---|
| 1 | Add and manage repositories | API and end-to-end tests |
| 2 | Scanning is correct | fixture repositories with known contents |
| 3 | Git history is correct | comparison with raw `git` output |
| 4 | Documents generate and export | API and end-to-end tests, including edit preservation |
| 5 | Tasks and decisions are managed | API and end-to-end tests |
| 6 | Handover packages export | ZIP opened and checked in a test |
| 7 | Both languages work | key-parity test and end-to-end language switch |
| 8 | AI can be disabled | test that no AI request occurs when disabled |
| 9 | Core works offline | end-to-end tests fail if any request leaves the machine |
| 10 | Automated tests pass | recorded test output |
| 11 | Sensitive files are excluded | planted fake secrets must not appear in any output |
| 12 | Installation is verified | clean install following the README |
