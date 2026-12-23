"""Optional AI. Nothing here runs unless the user turned AI on."""

import ipaddress
from typing import Any, Protocol
from urllib.parse import urlsplit

import httpx

from .errors import AppError


class Provider(Protocol):
    def models(self) -> list[dict[str, Any]]: ...
    def generate(self, model: str, prompt: str) -> str: ...


def is_loopback(url: str) -> bool:
    host = urlsplit(url).hostname or ""
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _is_cloud(model: dict[str, Any]) -> bool:
    """Ollama serves cloud models through the local address, so the address proves nothing."""
    name = str(model.get("name", "")).lower()
    return bool(model.get("remote_host") or model.get("remote_model")) or name.endswith((":cloud", "-cloud"))


class OllamaProvider:
    def __init__(
        self, base_url: str, allow_remote: bool, transport: httpx.BaseTransport | None = None
    ) -> None:
        parts = urlsplit(base_url)
        if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password:
            raise AppError("ai_bad_address", 422)
        if not allow_remote and not is_loopback(base_url):
            raise AppError("ai_remote_not_allowed", 403)
        self.allow_remote = allow_remote
        # trust_env=False ignores proxy settings, which could carry the text off this machine.
        self._client = httpx.Client(
            base_url=base_url, trust_env=False, follow_redirects=False, transport=transport, timeout=5
        )

    def _call(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        try:
            response = self._client.request(method, path, **kwargs)
            if response.status_code == 404:
                raise AppError("ai_model_missing", 409)
            if response.status_code == 400 and "context size" in response.text:
                raise AppError("ai_prompt_too_long", 413)
            if response.status_code != 200:
                raise AppError("ai_unavailable", 503)
            data = response.json()
        except httpx.TimeoutException as exc:
            raise AppError("ai_timeout", 503) from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise AppError("ai_unavailable", 503) from exc
        if not isinstance(data, dict):
            raise AppError("ai_unavailable", 503)
        return data

    def models(self) -> list[dict[str, Any]]:
        found = self._call("GET", "/api/tags").get("models") or []
        return [
            {"name": m["name"], "cloud": _is_cloud(m)} for m in found if isinstance(m, dict) and m.get("name")
        ]

    def generate(self, model: str, prompt: str) -> str:
        known = {m["name"]: m for m in self.models()}
        if model not in known:
            raise AppError("ai_model_missing", 409, model=model)
        if known[model]["cloud"] and not self.allow_remote:
            raise AppError("ai_remote_not_allowed", 403)
        # By default Ollama keeps 4096 tokens on small machines and silently drops the start of a longer
        # prompt, which is where our instructions are. Ask for enough room, and for an error if it still
        # does not fit. Measured: about 3 characters per token in English and Vietnamese.
        room = max(4096, len(prompt) // 2 + 1024)
        body = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "truncate": False,
            "options": {"num_ctx": room},
        }
        answer = self._call("POST", "/api/generate", json=body, timeout=300).get("response")
        if not isinstance(answer, str) or not answer.strip():
            raise AppError("ai_empty_answer", 503)
        return answer.strip()
