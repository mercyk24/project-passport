"""Rules for files that are never opened, and for hiding secrets in text."""

import re
from fnmatch import fnmatchcase
from typing import Any

_SENSITIVE_NAMES = (
    ".env", ".env.*", "*.env", ".envrc", "*.pem", "*.key", "*.p12", "*.pfx", "*.jks", "*.keystore", "*.kdbx",
    "*.ppk", "*.asc", "*.gpg", "id_rsa*", "id_dsa*", "id_ecdsa*", "id_ed25519*", ".netrc", "_netrc", ".npmrc",
    ".pypirc", ".pgpass", ".htpasswd", ".git-credentials", ".dockercfg", "credentials", "credentials.*",
    "*credentials*.json", "secret", "secrets", "secret.*", "secrets.*", "*.secret", "*.secrets",
    "service-account*.json", "service_account*.json", "client_secret*.json", "token.json", "tokens.json",
    "*.tfstate", "*.tfstate.*", "*.tfvars", "*.tfvars.json", "*.ovpn", "*.mobileprovision",
    "local.settings.json", "google-services.json", "googleservice-info.plist", "master.key",
)  # fmt: skip
_SENSITIVE_DIRS = frozenset({".ssh", ".aws", ".gnupg", ".azure", ".kube", "secrets", ".secrets"})
_SAFE_SUFFIXES = (".example", ".sample", ".template", ".dist")
_SOURCE_SUFFIXES = (
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".cs",
    ".rb",
    ".php",
    ".md",
)


def is_sensitive_path(path: str) -> bool:
    *parents, name = path.replace("\\", "/").lower().split("/")
    if any(part in _SENSITIVE_DIRS for part in parents):
        return True
    if name.endswith(_SAFE_SUFFIXES):
        return False
    # "secrets.py" or "credentials.ts" is source code. It is listed, but contents are never read.
    if name.startswith(("secret", "credentials")) and name.endswith(_SOURCE_SUFFIXES):
        return False
    return any(fnmatchcase(name, pattern) for pattern in _SENSITIVE_NAMES)


MASK = "[REDACTED]"
_SECRET_WORD = (  # noqa: S105 - a pattern, not a password
    r"(?:pass(?:word|wd|phrase)|secret|token|api[_-]?key|access[_-]?key|private[_-]?key|"
    r"client[_-]?secret|auth[_-]?token|credentials?)"
)
_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----.*?(?:-----END [A-Z0-9 ]*-----|\Z)", re.S
        ),
        MASK,
    ),
    (
        re.compile(
            r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|glpat-[\w-]{18,}|sk-[\w-]{20,}|"
            r"[rsp]k_(?:live|test)_[A-Za-z0-9]{16,}|xox[abeoprs]-[\w-]{10,}|(?:AKIA|ASIA)[A-Z0-9]{16}|"
            r"AIza[\w-]{30,}|npm_[A-Za-z0-9]{30,}|pypi-[\w-]{40,}|hf_[A-Za-z0-9]{30,}|"
            r"eyJ[\w-]{8,}\.eyJ[\w-]{8,}\.[\w-]{8,})"
        ),
        MASK,
    ),
    (
        re.compile(
            r"(?P<keep>\b[a-z][a-z0-9+.-]{1,20}://[^\s:/@]{0,200}:)(?!\[REDACTED\])[^\s/@]{1,500}(?=@)", re.I
        ),
        r"\g<keep>" + MASK,
    ),
    (re.compile(r"(?P<keep>\bBearer\s+)[\w.~+/-]{12,}=*", re.I), r"\g<keep>" + MASK),
    (
        re.compile(
            rf"(?P<keep>\b[\w.-]{{0,60}}?{_SECRET_WORD}[\w-]{{0,30}}[\"']?\s{{0,5}}[=:]\s{{0,5}})"
            rf"(?P<quote>[\"'`]?)(?!\[REDACTED\]|\$)(?=[^\s\"'`]*[\d!@#%^&*+/=_-])[^\s\"'`,;]{{6,}}(?P=quote)",
            re.I,
        ),
        r"\g<keep>\g<quote>" + MASK + r"\g<quote>",
    ),
)


def redact(text: str) -> tuple[str, int]:
    """Return text with likely secrets hidden, and how many were hidden."""
    total = 0
    for pattern, replacement in _PATTERNS:
        text, count = pattern.subn(replacement, text)
        total += count
    return text, total


def redact_value(value: Any) -> Any:
    """Apply redaction to every string inside a JSON-like value."""
    if isinstance(value, str):
        return redact(value)[0]
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    if isinstance(value, dict):
        return {key: redact_value(item) for key, item in value.items()}
    return value
