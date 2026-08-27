"""
brain/main.py

Entry point for the Brain module, standalone (before C wires this into
systemd/autostart). Run this directly to greet, unlock, and chat.

    python main.py

Flow: greet -> unlock (password, or voice once implemented) -> chat loop
using brain.handle_query() for every message.
"""

import sys
from config import settings
from ollama_client import is_ollama_running
from auth.password_gate import password_unlock
from brain import handle_query


def greet():
    print("=" * 50)
    print(" JARVIS-Linux — Personal Assistant (Brain module)")
    print("=" * 50)


def unlock() -> bool:
    if settings.VOICE_AUTH_ENABLED:
        from auth.voice_gate import voice_unlock
        try:
            return voice_unlock()
        except RuntimeError as e:
            print(str(e))
            return password_unlock()
    return password_unlock()


def main():
    greet()

    if not is_ollama_running():
        print("Ollama isn't running. Start it first with: ollama serve")
        sys.exit(1)

    if not unlock():
        print("Too many failed attempts. Locking.")
        sys.exit(1)

    print("\nUnlocked. Type 'exit' to quit.\n")
    history = None
    while True:
        user_text = input("You: ").strip()
        if user_text.lower() in ("exit", "quit"):
            print("Goodbye.")
            break
        if not user_text:
            continue

        answer, history = handle_query(user_text, history)
        print(f"Assistant: {answer}\n")


if __name__ == "__main__":
    main()
