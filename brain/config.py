"""
brain/config.py

All tunables live here, loaded from environment variables (via a .env file).
Never hardcode model names, ports, or secrets anywhere else in the brain code —
see CONTRIBUTING.md "Config over hardcoding".

Usage elsewhere:
    from config import settings
    settings.MODEL_NAME
"""

import os
from dataclasses import dataclass

# Loads .env into os.environ if python-dotenv is installed and a .env file exists.
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv is optional; falls back to real environment variables


@dataclass(frozen=True)
class Settings:
    OLLAMA_URL: str = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
    MODEL_NAME: str = os.getenv("MODEL_NAME", "qwen3:4b")
    CLOUD_MODEL_ENABLED: bool = os.getenv("CLOUD_MODEL_ENABLED", "false").lower() == "true"
    CLOUD_API_KEY: str = os.getenv("CLOUD_API_KEY", "")
    UNLOCK_PASSWORD: str = os.getenv("UNLOCK_PASSWORD", "changeme")
    VOICE_AUTH_ENABLED: bool = os.getenv("VOICE_AUTH_ENABLED", "false").lower() == "true"
    LOG_PATH: str = os.getenv("LOG_PATH", "./brain.log")


settings = Settings()
