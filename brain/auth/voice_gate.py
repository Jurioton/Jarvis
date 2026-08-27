"""
brain/auth/voice_gate.py

STRETCH GOAL — not required for Phase 1, and not fully implemented here.

Real speaker verification (matching a voice to a known person) is a
non-trivial ML task on its own — it needs a recorded voice "enrollment"
sample, an embedding model (e.g. via the `speechbrain` or `resemblyzer`
Python libraries), and a similarity threshold tuned to avoid both
false accepts and annoying false rejects.

This file defines the INTERFACE your main.py already expects, backed by
a placeholder that always fails closed (denies) until you implement it —
so the rest of the app can be built and tested now, safely, without a
half-working biometric gate pretending to be secure.

To implement for real later:
  1. pip install speechbrain (or resemblyzer)
  2. Record an enrollment sample per user, store its embedding locally.
  3. On unlock attempt, record a short clip, compute its embedding,
     compare cosine similarity to the enrollment embedding.
  4. Only return True above a tuned similarity threshold.
"""

from config import settings


def voice_unlock() -> bool:
    """Placeholder — always denies until real speaker verification is implemented."""
    if not settings.VOICE_AUTH_ENABLED:
        raise RuntimeError("Voice auth is not enabled/implemented yet. Use password_unlock() instead.")
    print("Voice auth is not implemented yet — denying by default (fail closed).")
    return False
