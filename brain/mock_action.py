"""
brain/mock_action.py

TEMPORARY stand-in for B's Action Layer + Consent Gate.
NEVER performs a real action — only prints/logs what WOULD happen.
Accepts a real Intent object matching shared/schema.py.

Swap this out once B hands off the real module:
    from mock_action import mock_execute      -->
    from actions.executor import execute
"""

import sys
import os
from dataclasses import asdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.schema import Intent


def _serializable(intent: Intent) -> dict:
    """Convert the dataclass (with Enum + datetime fields) into plain JSON-safe data."""
    d = asdict(intent)
    d["action_type"] = intent.action_type.value
    d["risk_level"] = intent.risk_level.value
    d["created_at"] = intent.created_at.isoformat()
    return d


def mock_execute(intent: Intent) -> dict:
    """Pretend to execute an intent. Real version (B's) would gate this on user approval."""
    import json
    print(f"[MOCK EXECUTE — nothing real happened] {json.dumps(_serializable(intent), indent=2)}")
    return {"status": "mocked", "intent": _serializable(intent)}