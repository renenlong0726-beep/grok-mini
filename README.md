# grok-mini

A tiny Python client for the Grok API (xAI). Zero dependencies — standard library only.

## Install

```bash
pip install .
```

Or just copy the `grokmini/` folder into your project; it has no dependencies.

## Setup

Create an API key at https://console.x.ai and set it as an environment variable:

```bash
export XAI_API_KEY="xai-..."
```

Note: the Grok API is billed from prepaid credits (minimum top-up $5). There is no free tier. A Grok subscription does not fund API usage.

## Usage

```python
from grokmini import GrokClient

client = GrokClient()  # reads XAI_API_KEY

# One question, one answer
print(client.ask("Say hello in one sentence."))

# Full chat history
reply = client.chat([
    {"role": "system", "content": "Answer briefly."},
    {"role": "user", "content": "What is 2 + 2?"},
])

# Streaming
for delta in client.chat_stream([{"role": "user", "content": "Count to five."}]):
    print(delta, end="", flush=True)

# Models available to your key
print(client.list_models())
```

Pass a key directly instead of the environment variable:

```python
client = GrokClient(api_key="xai-...", model="grok-4.3")
```

Command line:

```bash
python -m grokmini "your question here"
```

## API

- `GrokClient(api_key=None, base_url="https://api.x.ai/v1", model="grok-4.7", timeout=60)`
- `client.ask(prompt, **kwargs)` — one question, returns the reply text
- `client.chat(messages, model=None, temperature=None, max_tokens=None)` — chat completion, returns the reply text
- `client.chat_stream(messages, **kwargs)` — streams the reply as text deltas
- `client.list_models()` — returns the model ids available to your key

Errors raise `grokmini.GrokError` (with a `.status` HTTP code when the API answered).

## Tests

```bash
python -m unittest discover -s tests -v
```

No network access needed — HTTP is mocked.

## License

MIT. See [LICENSE](LICENSE).
