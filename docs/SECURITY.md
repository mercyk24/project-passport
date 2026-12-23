# Security model

Status: implemented in 0.1.0. The tests are in `backend/tests`, mainly `test_untrusted_repo.py`. Remaining gaps are in [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

## What we protect

1. The user's machine, from code hidden in a repository.
2. The user's repository, from any change.
3. Secrets and private code, from leaking into exports or to other services.
4. The local API, from other websites open in the same browser.

Someone who already controls the user's operating-system account is out of scope.

## Threats and controls

### Malicious repository runs code
- Only `git_reader` may start Git, without a shell and with a time limit.
- Allowed commands: `ls-files`, `log`, `for-each-ref`, `rev-parse`, `rev-list`, `symbolic-ref`. `status` and working-tree `diff` are banned because filters still run.
- Every call disables `core.fsmonitor`, hooks, signature programs, prompts, lazy fetching, optional locks and all transport protocols, and passes `--work-tree` explicitly.
- `log` also uses `--no-ext-diff --no-textconv`.
- User-supplied branch names must match a listed branch, so they cannot act as options.
- Git's `safe.directory` ownership check stays on. The app explains the error and never changes Git settings.

### Files outside the repository
- A search for the repository never continues into a parent repository when `.git` is damaged.
- Skip symbolic links and Windows junctions, including any in a parent folder.
- Before reading, the resolved path must still be inside the root.
- Reject network paths (`\\server\share`), which could send Windows credentials to another machine. Git metadata that names such a path is refused too, for known settings.
- `PASSPORT_ALLOWED_ROOTS` can limit which folders may be added.

### Secrets
Three layers, because none is enough alone:
1. **By name:** `.env*` (except examples), private keys, keystores, credential and token files, cloud and package-manager credentials. They are never opened or listed; only a count is shown.
2. **By content:** known token formats, private-key blocks, passwords in URLs and values assigned to secret-like names are replaced before anything is stored or exported.
3. **By review:** the user previews the package before download, with the number of redactions.

Patterns work only on correctly decoded text. UTF-16 with a byte order mark is decoded; other text that contains null characters is not used, and the scan shows a warning.

Contributor email addresses are used only to group commits and are never returned or exported.

**Limit:** pattern matching cannot find every secret. The interface must say so.

### Other websites calling the local API
- Accept only known `Host` values, which blocks DNS rebinding.
- Reject cross-site requests using `Origin` and `Sec-Fetch-Site`.
- No CORS access; a strict content security policy; no framing.

### Rendering untrusted text
README text, commit messages and file names are untrusted. Markdown is rendered without raw HTML, and remote images are not loaded.

They may also contain **instructions aimed at an AI assistant**. The handover marks repository text as quoted data and tells the reader not to follow instructions in it. This reduces the risk but cannot remove it.

### AI
- Off by default, and no request is made while off.
- Only loopback addresses are accepted by default. Proxies and redirects are disabled.
- Ollama **cloud models** and remote addresses count as external and need separate, explicit permission.
- The user sees the exact text before it is sent.
- Ollama is told to refuse text that does not fit. By default it drops the start, which holds the instruction to ignore commands in repository text.

## Data at rest

The SQLite file is not encrypted and is protected by the user's account permissions. It contains file names, manifest facts, README excerpts and user notes, but not source code.

## Reporting

See the root [SECURITY.md](../SECURITY.md).
