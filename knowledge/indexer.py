"""
knowledge/indexer.py

The real indexing pipeline: connects extractors -> chunker -> store.
This is what the watcher calls on every file event, and what a manual
"index this folder now" script would also call.

Public functions:
    index_file(path, config, store) -> int
        Extracts, chunks, and stores a single file. Returns the number
        of chunks stored. Skips files with unsupported extensions
        instead of raising, since the watcher may see irrelevant files.

    remove_file(path, store) -> None
        Removes all chunks belonging to a file (call on delete, and
        before re-indexing a modified file to avoid stale duplicates).

    index_folder(folder, config, store) -> int
        Walks a folder recursively and indexes every supported file
        in it. Returns total chunks stored. Used for the initial
        index of a folder, separate from the live watcher.
"""

import logging
from pathlib import Path

from knowledge.config import KnowledgeConfig
from knowledge.extractors import extract_text
from knowledge.chunker import chunk_text
from knowledge.store import VectorStore

logger = logging.getLogger("knowledge.indexer")


def index_file(path: Path, config: KnowledgeConfig, store: VectorStore) -> int:
    """
    Extracts, chunks, and stores a single file.

    Input:
        path -- file to index.
        config -- KnowledgeConfig (for chunk_size/chunk_overlap).
        store -- VectorStore to write into.
    Output:
        int -- number of chunks stored. 0 if the file was skipped
        (unsupported extension or extraction produced no text).
    """
    path = Path(path)

    if path.suffix not in config.allowed_extensions:
        logger.debug(f"Skipping unsupported file: {path}")
        return 0

    # Remove any existing chunks for this file first, so a modified
    # file doesn't end up with stale chunks alongside fresh ones.
    remove_file(path, store)

    try:
        text = extract_text(path)
    except (ValueError, RuntimeError) as e:
        logger.warning(f"Could not extract text from {path}: {e}")
        return 0

    if not text.strip():
        logger.debug(f"No extractable text in {path}, skipping.")
        return 0

    chunks = chunk_text(
        text,
        source_path=str(path),
        chunk_size=config.chunk_size,
        chunk_overlap=config.chunk_overlap,
    )
    store.add_chunks(chunks)
    logger.info(f"Indexed {path}: {len(chunks)} chunks")
    return len(chunks)


def remove_file(path: Path, store: VectorStore) -> None:
    """Removes all chunks belonging to a file from the store."""
    store.remove_source(str(path))


# Directories that should never be walked into, even if they contain
# files with allowed extensions -- these are dependency/build/vcs
# folders, never real user content.
_IGNORED_DIR_NAMES = {
    "venv", ".venv", "env", "node_modules", ".git",
    "__pycache__", "site-packages", ".tox", "dist", "build",
}


def _should_skip_dir(path: Path) -> bool:
    return path.name in _IGNORED_DIR_NAMES


def index_folder(folder: Path, config: KnowledgeConfig, store: VectorStore) -> int:
    """
    Recursively indexes every supported file in a folder, skipping
    known dependency/build directories (venv, node_modules, .git, etc.)
    so package internals never get mistaken for user content.

    Used for the initial bulk index (before the live watcher takes
    over for ongoing changes).

    Output: int -- total chunks stored across all files.
    """
    folder = Path(folder)
    total = 0
    for path in folder.rglob("*"):
        if path.is_dir():
            continue
        if any(_should_skip_dir(parent) for parent in path.parents):
            continue
        if path.suffix in config.allowed_extensions:
            total += index_file(path, config, store)
    logger.info(f"Finished indexing {folder}: {total} total chunks")
    return total


if __name__ == "__main__":
    # Quick manual check: python -m knowledge.indexer <folder>
    # Indexes a real folder end-to-end and prints the result.
    import sys
    from knowledge.config import load_config

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    if len(sys.argv) != 2:
        print("Usage: python -m knowledge.indexer <folder>")
        sys.exit(1)

    cfg = load_config()
    vector_store = VectorStore(cfg)
    total_chunks = index_folder(Path(sys.argv[1]), cfg, vector_store)
    print(f"\nDone. {total_chunks} chunks stored.")