"""Command line: python -m grokmini "your question here"."""

import sys

from .client import GrokClient, GrokError


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print('usage: python -m grokmini "your question here"', file=sys.stderr)
        return 2
    try:
        client = GrokClient()
        print(client.ask(" ".join(argv)))
    except GrokError as exc:
        print(f"grok-mini: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
