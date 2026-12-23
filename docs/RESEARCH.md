# Phase 0 research

Date: 2026-12-23. Sources are linked inline. Star counts, licences and last-push dates came from the GitHub API on that day.

## Summary

Every single part of Project Passport already exists somewhere as a good tool. What I did not find in this search is one local tool that joins **facts read from the repository** with **knowledge the developer records**, marks which is which, and says how old each fact is. That is the proposed differentiation.

This was a desk review of public pages. No competitor was installed or benchmarked, and no users were interviewed, so demand is still an assumption (see "Unproven").

## Existing products

| Product | What it does | Strengths | Gap relative to our goal |
|---|---|---|---|
| [Repomix](https://github.com/yamadashy/repomix) (MIT, 30k stars) | Packs a repository into one AI-readable file | Respects `.gitignore`, scans for secrets, counts tokens | Exports source code, not progress, tasks or decisions |
| [Gitingest](https://github.com/coderamp-labs/gitingest) (MIT, 16k) | Turns a Git URL into a prompt-friendly extract | Very low friction | Same as above |
| [DeepWiki-Open](https://github.com/AsyncFuncAI/deepwiki-open) (MIT, 19k) | Generates a wiki for a repository with an LLM | Rich output; [can run with Ollama](https://deepwiki.com/AsyncFuncAI/deepwiki-open/1.1-getting-started) | Needs a model; prose is generated, so facts and guesses are mixed |
| [Backlog.md](https://github.com/MrLesk/Backlog.md) (MIT, 8k) | Tasks, plans, decisions and docs as Markdown in the repo, with a web board | Works with many agents; data travels with the code | Writes into the repository; its focus is work items, not scanned facts |
| [Onefetch](https://github.com/o2sh/onefetch) (MIT, 12k) | Shows repository information in the terminal | Fast, offline | A display, with no stored knowledge |
| [Cline Memory Bank](https://docs.cline.bot/features/memory-bank) | A set of Markdown files the assistant reads at session start | Simple, proven habit | A method that relies on the assistant keeping the files true |
| [Handover](https://github.com/44-pixels/handover-mcp) (MIT client, 4) | Shared, versioned context between agents and people | Closest to our handover goal; has authorship and history | Goes through a **hosted** server |
| [sopig/handoff](https://github.com/sopig/handoff) (MIT, 0) | Moves chat transcripts between local agents | Fully local | Transfers conversations, not structured project knowledge |

`AGENTS.md` is a convention that many coding agents read. We should produce output that works with it instead of inventing another format.

## Market gap and differentiation

Backlog.md is the strongest overlap: it already covers tasks **and** decisions. Competing on task management alone would be a mistake. Our distinct position is:

1. **Provenance.** Each statement is labelled *verified* (with its source file or commit), *inferred*, *user-recorded* or *AI-generated*.
2. **Freshness.** Each package records the commit it was built from and warns when the repository has moved on.
3. **Read-only.** The tool never writes to the user's repository.
4. **Useful with no AI and no network.** AI is an extra, not the engine.
5. **Vietnamese and English** as equal languages, including generated documents.

If only one thing is excellent in the MVP, it should be the handover package.

## Technical experiments

Throwaway tests in a temporary folder, on Windows 11, Git 2.47.1 and Python 3.14.4. No product code was written.

| Question | Result | Consequence |
|---|---|---|
| Can a repository run code when we only read it? | Yes. Plain `git status` and `git diff` ran the repo-configured `core.fsmonitor`, clean filter and external diff programs | All Git calls go through one hardened wrapper |
| Do hardened `ls-files`, `log` and `for-each-ref` avoid that? | Yes. Nothing ran and the index was unchanged | These form the allowed command list |
| Is hardened `git status` safe? | **No.** The clean filter still ran | Never call `status` or a working-tree `diff`; the app will not show uncommitted changes |
| Does `git ls-files --others` stay inside the repo on Windows? | **No.** It listed a file through a directory junction. Python's `islink` returned false for it | Check junctions and resolved paths ourselves |
| Can `core.worktree` point the scan elsewhere? | Yes by default; passing `--work-tree` explicitly stopped it | Always pass `--work-tree` |
| Is reading history fast enough? | On a synthetic repo with 20,000 commits and 20,000 files: 0.3 s for all commit metadata, 0.1 s for file changes in 500 commits, 0.1 s to list files | On-demand reads with limits; no history cache in the MVP |
| Do backend packages resolve on Python 3.14? | Yes, as prebuilt wheels, including the PostgreSQL driver | Support Python 3.12 to 3.14 |

The performance repo is synthetic with tiny files. Real large repositories may be slower.

## GitPython

The brief names GitPython. Recent advisories include [CVE-2026-87817](https://advisories.gitlab.com/pypi/gitpython/CVE-2026-87817/) (repository content can impersonate the Git directory, leading to code execution; fixed in 3.1.60), [CVE-2026-44244](https://advisories.gitlab.com/pypi/gitpython/CVE-2026-44244/) and [GHSA-3rp5-jjmw-4wv2](https://advisories.gitlab.com/pypi/gitpython/GHSA-3rp5-jjmw-4wv2/).

The current release, 3.2.1, has no open advisory on PyPI, so this is not a claim that it is unsafe today. The reason to avoid it is control: opening unfamiliar repositories is our main job, and we need exact flags on every call. See decision D-003.

## Ollama is not always local

Ollama can run [cloud models](https://docs.ollama.com/cloud) through the same local API. A `localhost` address therefore does **not** prove that data stays on the machine. The adapter must detect cloud models and treat them as external.

## Unproven

- That developers will keep recording tasks and decisions in a separate app. This is the biggest product risk.
- That a structured package helps the next assistant more than a hand-written note. We should test this on real projects after the MVP.
- Behaviour on macOS and Linux, and against a running Ollama. Neither was available at the time; [SESSION_HANDOVER.md](SESSION_HANDOVER.md) has later results.
