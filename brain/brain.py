"""
brain/brain.py

The core decision loop: given a user message, decide whether to
(a) answer directly, (b) ask the Knowledge Layer (A2) for context, or
(c) hand off a structured Intent for the Action Layer (B) to review.

"retrieve" is handled entirely inside the brain — it is NEVER packaged
as an Intent, since Intent is only for real-world side-effecting actions
that cross the boundary into B's world (per shared/schema.py).

A1 NEVER executes side-effecting actions itself — see CONTRIBUTING.md.
"""

import json
import re
import sys
import os
import logging

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.schema import Intent, ActionType, RiskLevel

from ollama_client import ask_model
from tool_prompt import build_history
from config import settings

# swap these two imports once A2 / B hand off their real modules
from mock_retrieve import retrieve
from mock_action import mock_execute

logging.basicConfig(filename=settings.LOG_PATH, level=logging.INFO)


def _extract_json(text: str) -> dict | None:
    """
    Models frequently wrap JSON in markdown fences or add stray words.
    Try a few forgiving strategies before giving up and treating it as plain text.
    """
    text = text.strip()

    fence_match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
    candidate = fence_match.group(1) if fence_match else text

    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        brace_match = re.search(r"\{.*\}", candidate, re.DOTALL)
        if brace_match:
            try:
                return json.loads(brace_match.group(0))
            except json.JSONDecodeError:
                return None
        return None


def handle_query(user_text: str, history: list[dict] | None = None) -> tuple[str, list[dict]]:
    """
    Process one user message.

    Returns:
        (result_text, updated_history)
    """
    history = build_history(user_text, history)
    raw_reply = ask_model(history)
    parsed = _extract_json(raw_reply)

    if parsed is None:
        history.append({"role": "assistant", "content": raw_reply})
        return raw_reply, history

    action = parsed.get("action_type")
    logging.info(f"Parsed model output: {parsed}")

    if action == "retrieve":
        query = parsed.get("query", user_text)
        chunks = retrieve(query)  # list[Chunk]
        context_text = "\n".join(f"- ({c.source_path}) {c.text}" for c in chunks)

        follow_up = (
            f"Here is retrieved context from the user's files:\n{context_text}\n\n"
            f"Using only this context (and general knowledge if the context doesn't cover it), "
            f"answer the user's original question: {parsed.get('source_query', user_text)}"
        )
        history.append({"role": "user", "content": follow_up})
        final_answer = ask_model(history)
        history.append({"role": "assistant", "content": final_answer})
        return final_answer, history

    elif action in (a.value for a in ActionType):
        # Build a real Intent object matching shared/schema.py exactly.
        intent = Intent(
            action_type=ActionType(action),
            risk_level=RiskLevel.SIDE_EFFECTING,
            parameters=parsed.get("parameters", {}),
            source_query=parsed.get("source_query", user_text),
        )
        result = mock_execute(intent)
        history.append({"role": "assistant", "content": json.dumps(parsed)})
        summary = f"(would perform: {intent.action_type.value} — {intent.parameters}) [mock result: {result['status']}]"
        return summary, history

    else:
        # Model produced JSON but not a recognized action_type — treat as plain text fallback.
        history.append({"role": "assistant", "content": raw_reply})
        return raw_reply, history


if __name__ == "__main__":
    test_queries = [
        "What's the capital of Japan?",
        "What does my notes file say about the deadline?",
        "Send an email to john@example.com saying I'll be late",
        "Open the calculator",
    ]
    h = None
    for q in test_queries:
        print(f"\nUser: {q}")
        answer, h = handle_query(q, h)
        print(f"Result: {answer}")