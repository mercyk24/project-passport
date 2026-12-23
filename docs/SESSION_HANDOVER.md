# Session handover

## 2026-12-23: research and planning

The owner limited this session to research, planning and architecture documents. The MVP starts only when the owner asks for it after reading the report.

**Completed**
- Reviewed eight existing tools and identified the differentiation.
- Tested the riskiest Git, Windows path, performance and Python 3.14 assumptions in a temporary folder.
- Wrote the requirements, architecture, security model, schema, API design, decisions and roadmap.

**Test results**
- There is no product code, so there are no automated tests.
- Experiment results are in [RESEARCH.md](RESEARCH.md#technical-experiments).

**Waiting for the owner**
1. Approval of the architecture.
2. Licence choice (D-001).
3. Agreement to call Git directly instead of using GitPython (D-003).

D-002 (never write to a repository) is worth confirming at the same time.

**Next step after approval**

Start roadmap stage 2a. Write the malicious-repository tests before the Git reader: `core.fsmonitor`, clean filter, textconv, external diff, signature program, `core.worktree`, symbolic link, junction, and a file name with Vietnamese characters.

**Environment**

Windows 11, Python 3.14.4 (3.12 and 3.13 also present), Node 24.15.0, Git 2.47.1, Edge and Chrome. Docker and Ollama are missing. The project's Claude settings ask for confirmation before `npx` commands, so prefer scripts in `package.json`.
