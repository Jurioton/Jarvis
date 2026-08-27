"""
brain/ollama_client.py

Thin wrapper around Ollama's local HTTP API. This is the ONLY file that
should know how to talk to Ollama — everyone else calls ask_model().
"""

import requests
from config import settings


def ask_model(messages: list[dict], model: str | None = None) -> str:
    """
    Send a chat-style message list to the local model and return its reply.

    Args:
        messages: list of {"role": "system"|"user"|"assistant", "content": str}
        model: override the configured model name (optional)

    Returns:
        The model's reply text (str).

    Raises:
        requests.HTTPError if Ollama isn't running or the request fails.
    """
    payload = {
        "model": model or settings.MODEL_NAME,
        "messages": messages,
        "stream": False,
    }
    response = requests.post(settings.OLLAMA_URL, json=payload, timeout=200)
    response.raise_for_status()
    return response.json()["message"]["content"]


def is_ollama_running() -> bool:
    """Quick health check, used at startup so we can fail with a clear message."""
    try:
        requests.get(settings.OLLAMA_URL.replace("/api/chat", "/"), timeout=3)
        return True
    except requests.RequestException:
        return False


if __name__ == "__main__":
    if not is_ollama_running():
        print("Ollama doesn't seem to be running. Start it with: ollama serve")
    else:
        reply = ask_model([{"role": "user", "content": "Say hello in one sentence."}])
        print(reply)
