"""grok-mini: a tiny Python client for the Grok API (xAI)."""

from .client import DEFAULT_MODEL, KNOWN_MODELS, GrokClient, GrokError, __version__

__all__ = ["GrokClient", "GrokError", "DEFAULT_MODEL", "KNOWN_MODELS", "__version__"]
