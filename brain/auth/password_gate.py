"""
brain/auth/password_gate.py

MVP unlock mechanism: a simple password prompt, gating the assistant
(not the OS login itself — see the README note on scope).
"""

import getpass
from config import settings


def password_unlock(max_attempts: int = 3) -> bool:
    """Prompt for a password, compare against configured value. Returns True if unlocked."""
    for attempt in range(max_attempts):
        entered = getpass.getpass("Enter password to unlock JARVIS: ")
        if entered == settings.UNLOCK_PASSWORD:
            return True
        print(f"Incorrect password. {max_attempts - attempt - 1} attempts left.")
    return False
