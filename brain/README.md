# Brain Module (A1 — Reasoning Engine)

## Folder tree

```
jarvis-linux/
├── shared/
│   └── schema.py          # THE CONTRACT — Intent + Chunk shapes, owned by whole team
└── brain/
    ├── .env.example        # copy to .env, fill in real values, never commit .env
    ├── config.py            # loads all settings from .env, no hardcoding anywhere else
    ├── ollama_client.py      # only file that talks to Ollama's HTTP API
    ├── tool_prompt.py        # the system prompt teaching the model to output intents
    ├── brain.py              # core decision loop: answer / retrieve / hand off intent
    ├── mock_retrieve.py       # TEMP stand-in for A2's real retrieve() — swap later
    ├── mock_action.py         # TEMP stand-in for B's real execute() — swap later
    ├── main.py                 # entry point: greet -> unlock -> chat loop
    ├── requirements.txt
    ├── auth/
    │   ├── __init__.py
    │   ├── password_gate.py    # MVP unlock: password prompt
    │   └── voice_gate.py        # STRETCH GOAL stub, not implemented — see file docstring
    └── tests/
        └── test_brain.py         # JSON-parsing sanity tests, run with pytest
```

## Why it's structured this way

- **`shared/schema.py`** lives outside `brain/` because A2 and B need to import it too — it's the single source of truth for field names across the whole team. Never redefine the intent shape locally in `brain/`.
- **`ollama_client.py`** is isolated so if you ever swap Ollama for something else, only this one file changes.
- **`mock_retrieve.py` / `mock_action.py`** are clearly named as temporary per CONTRIBUTING.md — when A2 and B hand off real modules, you change one import line each, nothing else.
- **`auth/`** is separated from the core brain logic on purpose: unlocking the assistant is a different concern from reasoning about a query, and keeping it separate means C can later wire it into autostart without touching `brain.py`.

## How to run it yourself (Linux or WSL/Windows with Ollama installed)

```bash
cd brain
python3 -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then edit .env, set a real UNLOCK_PASSWORD

ollama serve                      # in a separate terminal, if not already running
ollama pull qwen3:4b

python main.py
```

## How to test just the decision logic (no Ollama needed)

```bash
python -m pytest tests/ -v
```

## What's real vs. mocked right now

| Piece | Status |
|---|---|
| Ollama connection, chat loop | Real |
| Tool-selection (plain text vs. JSON intent) | Real, needs more prompt tuning |
| File retrieval (`retrieve()`) | **Mocked** — waiting on A2 |
| Action execution (`mock_execute()`) | **Mocked** — waiting on B, and even then must go through B's Consent Gate |
| Password unlock | Real (MVP) |
| Voice unlock | **Stub only, fails closed** — real speaker verification not yet implemented |
| Autostart on boot | Not here — this is C's Lifecycle Manager, this module just needs to be runnable as a script for C to wrap |

## Next steps for you (A1)

1. Run it, throw messy/ambiguous queries at it, note where tool-selection breaks.
2. Tighten `tool_prompt.py` based on real failures — add more few-shot examples for cases it gets wrong.
3. Once A2 hands off `retrieve()`, swap the import in `brain.py`.
4. Once B hands off `execute()`, swap the import in `brain.py` — but real execution must always go through B's Consent Gate, never called directly from here.
