"""Quickstart: ask Grok one question and stream the next one.

Set XAI_API_KEY first (create a key at https://console.x.ai).
"""

from grokmini import GrokClient

client = GrokClient()

print("--- one shot ---")
print(client.ask("Say hello in one sentence."))

print("--- streaming ---")
for delta in client.chat_stream([{"role": "user", "content": "Count to five."}]):
    print(delta, end="", flush=True)
print()

print("--- models ---")
print(client.list_models())
