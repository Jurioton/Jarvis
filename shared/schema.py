"""
shared/schema.py

Shared interface definitions for JARVIS-Linux.
Owned by C, but drafted here by A for team review (per spec section 10).

Everyone imports from this file rather than redefining their own version
of these types. Propose changes in the group chat before editing (per
CONTRIBUTING.md) -- this file is the #1 way to silently break someone
else's work if edited without a heads-up.
"""

from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from typing import Optional, Any


# ---------------------------------------------------------------------------
# A -> B: the Intent object
# What the Reasoning Engine ("Brain") hands to the Action Layer ("Hands")
# after deciding a tool call is needed.
# ---------------------------------------------------------------------------

class ActionType(str, Enum):
    LAUNCH_APP = "launch_app"
    SEND_EMAIL = "send_email"
    RUN_SHELL = "run_shell"
    # extend as new tools are added -- propose in group chat first


class RiskLevel(str, Enum):
    READ_ONLY = "read_only"       # executes immediately, no consent gate
    SIDE_EFFECTING = "side_effecting"  # must route through Consent Gate


@dataclass
class Intent:
    action_type: ActionType
    risk_level: RiskLevel
    parameters: dict[str, Any]     # e.g. {"recipient": ..., "subject": ..., "body": ...}
    source_query: str              # original user request, for logging/audit
    requires_confirmation: bool = True  # B should treat this as authoritative,
                                         # not re-derive it from action_type alone
    created_at: datetime = field(default_factory=datetime.utcnow)


# ---------------------------------------------------------------------------
# Knowledge Layer -> Brain: the Chunk type
# What retrieval returns for the Reasoning Engine to use as context.
# ---------------------------------------------------------------------------

@dataclass
class Chunk:
    text: str
    source_path: str
    chunk_index: int               # position within the source document
    score: float                   # similarity score from retrieval
    metadata: Optional[dict[str, Any]] = None  # e.g. {"page": 3, "modified": ...}


# ---------------------------------------------------------------------------
# B -> C: the Log entry format
# Every side-effecting action gets logged this way (FR8).
# ---------------------------------------------------------------------------

class LogOutcome(str, Enum):
    APPROVED_EXECUTED = "approved_executed"
    REJECTED_BY_USER = "rejected_by_user"
    FAILED = "failed"


@dataclass
class LogEntry:
    timestamp: datetime
    action_type: ActionType
    parameters: dict[str, Any]
    outcome: LogOutcome
    error: Optional[str] = None