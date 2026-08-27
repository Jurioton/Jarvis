"""
brain/mock_retrieve.py

TEMPORARY stand-in for A2's real Knowledge Layer.
Returns actual Chunk objects matching shared/schema.py exactly.

Swap this out once A2 hands off the real module:
    from mock_retrieve import retrieve      -->
    from knowledge.retrieval import retrieve
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.schema import Chunk


def retrieve(query: str, k: int = 3) -> list[Chunk]:
    """Fake retrieval — returns plausible-looking Chunk objects for testing."""
    fake_chunks = [
        Chunk(text="The project deadline is next Friday at 5pm.", source_path="notes.txt", chunk_index=0, score=0.91, metadata=None),
        Chunk(text="Budget review meeting moved to Thursday.", source_path="meeting_notes.md", chunk_index=0, score=0.74, metadata=None),
        Chunk(text="Client prefers email over Slack for updates.", source_path="client_notes.txt", chunk_index=0, score=0.62, metadata=None),
    ]
    return fake_chunks[:k]