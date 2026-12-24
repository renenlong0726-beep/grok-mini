"""A tiny Python client for the Grok API (xAI).

Zero dependencies — standard library only.

Quick start::

    from grokmini import GrokClient

    client = GrokClient()  # reads XAI_API_KEY from the environment
    print(client.ask("Say hello in one sentence."))

Get an API key at https://console.x.ai (API usage is billed from
prepaid credits; there is no free tier).
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

__version__ = "0.1.0"

DEFAULT_BASE_URL = "https://api.x.ai/v1"
DEFAULT_MODEL = "grok-4.7"
DEFAULT_TIMEOUT = 60

# Models known to exist on the xAI API (December 2026). The API itself
# is the authority — see client.list_models() for the live list.
KNOWN_MODELS = (
    "grok-4.7",
    "grok-4.6",
    "grok-4.5",
    "grok-4.3",
    "grok-4.20",
)


class GrokError(Exception):
    """Raised when the Grok API returns an error or the request fails."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise GrokError("unexpected redirect from the Grok API")


class GrokClient:
    """Minimal client for the Grok API (OpenAI-compatible endpoints)."""

    def __init__(self, api_key=None, base_url=DEFAULT_BASE_URL,
                 model=DEFAULT_MODEL, timeout=DEFAULT_TIMEOUT):
        self.api_key = api_key or os.environ.get("XAI_API_KEY")
        if not self.api_key:
            raise GrokError(
                "no API key: pass api_key=... or set the XAI_API_KEY "
                "environment variable (create one at https://console.x.ai)"
            )
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self._opener = urllib.request.build_opener(_NoRedirect())

    # -- public API ----------------------------------------------------

    def ask(self, prompt, **kwargs):
        """Ask one question, return the reply text."""
        messages = [{"role": "user", "content": prompt}]
        return self.chat(messages, **kwargs)

    def chat(self, messages, model=None, temperature=None,
             max_tokens=None, stream=False):
        """Send chat messages, return the assistant's reply text.

        ``messages`` is a list of {"role": ..., "content": ...} dicts.
        Pass ``stream=True`` to get an iterator of text deltas instead.
        """
        payload = {"model": model or self.model, "messages": list(messages)}
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if stream:
            payload["stream"] = True
            return self._iter_stream(payload)
        data = self._request("POST", "/chat/completions", payload)
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise GrokError(f"unexpected response shape: {data!r}")

    def chat_stream(self, messages, **kwargs):
        """Stream the assistant's reply as an iterator of text deltas."""
        return self.chat(messages, stream=True, **kwargs)

    def list_models(self):
        """Return the ids of the models available to this API key."""
        data = self._request("GET", "/models")
        return [item["id"] for item in data.get("data", [])]

    # -- internals -----------------------------------------------------

    def _headers(self):
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": f"grok-mini/{__version__}",
        }

    def _request(self, method, path, payload=None, retries=1):
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(
            self.base_url + path, data=body, headers=self._headers(),
            method=method,
        )
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")
            try:
                detail = json.loads(detail).get("error", {}).get("message", detail)
            except (ValueError, AttributeError):
                pass
            if exc.code == 429 and retries > 0:
                time.sleep(2)
                return self._request(method, path, payload, retries - 1)
            raise GrokError(f"Grok API error {exc.code}: {detail}", status=exc.code)
        except urllib.error.URLError as exc:
            raise GrokError(f"could not reach the Grok API: {exc.reason}")

    def _iter_stream(self, payload):
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + "/chat/completions", data=body,
            headers=self._headers(), method="POST",
        )
        try:
            response = self._opener.open(request, timeout=self.timeout)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")
            raise GrokError(f"Grok API error {exc.code}: {detail}", status=exc.code)
        except urllib.error.URLError as exc:
            raise GrokError(f"could not reach the Grok API: {exc.reason}")
        with response:
            for raw in response:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                chunk = line[5:].strip()
                if chunk == "[DONE]":
                    break
                try:
                    delta = json.loads(chunk)["choices"][0]["delta"]
                except (KeyError, IndexError, ValueError, TypeError):
                    continue
                if delta.get("content"):
                    yield delta["content"]
