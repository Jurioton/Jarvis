"""
knowledge/config.py

Loads and validates Knowledge Layer settings from .env.
Per CONTRIBUTING.md: "Config over hardcoding" -- nothing here should be
hardcoded in the actual watcher/extractor/chunker/retrieval logic. Import
this module and use the values below instead.
"""

import os
from pathlib import Path
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass
class KnowledgeConfig:
    indexed_folders: list[Path]
    allowed_extensions: list[str]
    embedding_model: str
    chroma_dir: Path
    chunk_size: int
    chunk_overlap: int
    retrieval_top_k: int


def _parse_folder_list(raw: str) -> list[Path]:
    folders = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        path = Path(part).expanduser()
        if not path.exists():
            raise ValueError(
                f"Configured folder does not exist: {path}. "
                f"Check KNOWLEDGE_INDEXED_FOLDERS in your .env."
            )
        if not path.is_dir():
            raise ValueError(f"Configured path is not a folder: {path}")
        folders.append(path)
    if not folders:
        raise ValueError(
            "KNOWLEDGE_INDEXED_FOLDERS is empty. Per FR9, at least one "
            "folder must be explicitly configured -- there is no default "
            "full-filesystem scope."
        )
    return folders


def load_config() -> KnowledgeConfig:
    raw_folders = os.environ.get("KNOWLEDGE_INDEXED_FOLDERS", "")
    raw_extensions = os.environ.get("KNOWLEDGE_ALLOWED_EXTENSIONS", ".txt,.md,.pdf,.docx")

    return KnowledgeConfig(
        indexed_folders=_parse_folder_list(raw_folders),
        allowed_extensions=[e.strip() for e in raw_extensions.split(",") if e.strip()],
        embedding_model=os.environ.get("KNOWLEDGE_EMBEDDING_MODEL", "all-MiniLM-L6-v2"),
        chroma_dir=Path(os.environ.get("KNOWLEDGE_CHROMA_DIR", "./data/chroma")).expanduser(),
        chunk_size=int(os.environ.get("KNOWLEDGE_CHUNK_SIZE", 500)),
        chunk_overlap=int(os.environ.get("KNOWLEDGE_CHUNK_OVERLAP", 50)),
        retrieval_top_k=int(os.environ.get("KNOWLEDGE_RETRIEVAL_TOP_K", 5)),
    )


if __name__ == "__main__":
    # Quick manual check: run `python knowledge/config.py` to confirm
    # your .env is set up correctly.
    cfg = load_config()
    print("Config loaded successfully:")
    print(f"  Indexed folders: {cfg.indexed_folders}")
    print(f"  Allowed extensions: {cfg.allowed_extensions}")
    print(f"  Embedding model: {cfg.embedding_model}")
    print(f"  Chroma dir: {cfg.chroma_dir}")
    print(f"  Chunk size/overlap: {cfg.chunk_size}/{cfg.chunk_overlap}")
    print(f"  Retrieval top_k: {cfg.retrieval_top_k}")