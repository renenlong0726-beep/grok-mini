"""Unit tests for grok-mini. No network access — HTTP is mocked."""

import json
import unittest
from unittest.mock import MagicMock, patch

from grokmini import DEFAULT_MODEL, GrokClient, GrokError


def _fake_response(payload):
    response = MagicMock()
    response.read.return_value = json.dumps(payload).encode("utf-8")
    response.__enter__.return_value = response
    response.__exit__.return_value = False
    return response


class TestGrokClient(unittest.TestCase):
    def setUp(self):
        self.client = GrokClient(api_key="xai-test-key")

    def test_missing_key_raises(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(GrokError):
                GrokClient()

    def test_ask_returns_text_and_posts_correct_payload(self):
        fake = _fake_response(
            {"choices": [{"message": {"role": "assistant", "content": "hi"}}]}
        )
        with patch.object(self.client, "_opener") as opener:
            opener.open.return_value = fake
            text = self.client.ask("hello")
        self.assertEqual(text, "hi")
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.x.ai/v1/chat/completions")
        self.assertEqual(request.get_header("Authorization"), "Bearer xai-test-key")
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["model"], DEFAULT_MODEL)
        self.assertEqual(payload["messages"], [{"role": "user", "content": "hello"}])

    def test_chat_accepts_model_and_options(self):
        fake = _fake_response(
            {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}
        )
        with patch.object(self.client, "_opener") as opener:
            opener.open.return_value = fake
            self.client.chat([{"role": "user", "content": "x"}],
                             model="grok-4.3", temperature=0.5, max_tokens=10)
        payload = json.loads(opener.open.call_args.args[0].data.decode("utf-8"))
        self.assertEqual(payload["model"], "grok-4.3")
        self.assertEqual(payload["temperature"], 0.5)
        self.assertEqual(payload["max_tokens"], 10)

    def test_list_models(self):
        fake = _fake_response({"data": [{"id": "grok-4.7"}, {"id": "grok-4.3"}]})
        with patch.object(self.client, "_opener") as opener:
            opener.open.return_value = fake
            models = self.client.list_models()
        self.assertEqual(models, ["grok-4.7", "grok-4.3"])
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.x.ai/v1/models")
        self.assertEqual(request.get_method(), "GET")

    def test_http_error_becomes_grok_error(self):
        import urllib.error
        error = urllib.error.HTTPError(
            "https://api.x.ai/v1/chat/completions", 401, "Unauthorized", {}, None,
        )
        error.read = lambda: b'{"error": {"message": "Incorrect API key provided."}}'
        with patch.object(self.client, "_opener") as opener:
            opener.open.side_effect = error
            with self.assertRaises(GrokError) as ctx:
                self.client.ask("hello")
        self.assertEqual(ctx.exception.status, 401)
        self.assertIn("Incorrect API key", str(ctx.exception))

    def test_stream_yields_deltas(self):
        lines = [
            b'data: {"choices": [{"delta": {"content": "Hel"}}]}\n',
            b'data: {"choices": [{"delta": {"content": "lo"}}]}\n',
            b'data: [DONE]\n',
        ]
        fake = MagicMock()
        fake.__iter__.return_value = iter(lines)
        fake.__enter__.return_value = fake
        fake.__exit__.return_value = False
        with patch.object(self.client, "_opener") as opener:
            opener.open.return_value = fake
            text = "".join(self.client.chat_stream([{"role": "user", "content": "hi"}]))
        self.assertEqual(text, "Hello")


if __name__ == "__main__":
    unittest.main()
