"""
brain/tests/test_brain.py

Run with: python -m pytest tests/  (from the brain/ folder)
Basic sanity checks for JSON extraction, since real models are messy
about formatting (markdown fences, stray text, etc).
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from brain import _extract_json


def test_plain_json():
    text = '{"action_type": "open_app", "params": {"app_name": "calculator"}, "confidence": 0.9, "source_query": "open calculator"}'
    result = _extract_json(text)
    assert result["action_type"] == "open_app"


def test_json_in_markdown_fence():
    text = '```json\n{"action_type": "open_app", "params": {"app_name": "calculator"}, "confidence": 0.9, "source_query": "open calculator"}\n```'
    result = _extract_json(text)
    assert result["action_type"] == "open_app"


def test_plain_text_returns_none():
    text = "The capital of France is Paris."
    result = _extract_json(text)
    assert result is None


def test_json_with_stray_text():
    text = 'Sure, here you go:\n{"action_type": "open_app", "params": {"app_name": "calculator"}, "confidence": 0.9, "source_query": "open calculator"}'
    result = _extract_json(text)
    assert result["action_type"] == "open_app"


if __name__ == "__main__":
    test_plain_json()
    test_json_in_markdown_fence()
    test_plain_text_returns_none()
    test_json_with_stray_text()
    print("All tests passed.")
