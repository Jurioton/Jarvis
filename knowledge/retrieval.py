"""
knowledge/retrieval.py

The single public entry point for the entire Knowledge Layer. Brain
should import ONLY this function -- never reach into store.py,
chunker.py, or extractors.py directly. This keeps Knowledge's internals
free to change without breaking Brain's code.

Public function:
    retrieve(query: str, top_k: int | None = None) -> list[Chunk]
        Input: a natural-language query string, and optionally how many
            results to return (defaults to config.retrieval_top_k).
        Output: list[Chunk], ordered most-relevant first, each with
            .text, .source_path, .chunk_index, and .score populated.
            Returns an empty list if the store has nothing indexed yet
            or nothing matches.
"""

import logging

from shared.schema import Chunk
from knowledge.config import load_config
from knowledge.store import get_store

logger = logging.getLogger("knowledge.retrieval")


def retrieve(query: str, top_k: int | None = None) -> list[Chunk]:
    """
    Retrieves the most relevant chunks for a natural-language query.

    This is the ONLY function Brain should call from the Knowledge
    Layer. Internally it goes through the shared vector store, but
    callers don't need to know that.

    Input:
        query -- the user's natural-language question or search text.
        top_k -- how many chunks to return. If omitted, uses the
            default from config (KNOWLEDGE_RETRIEVAL_TOP_K).
    Output:
        list[Chunk] -- ordered most-relevant first. Empty list if the
        store is empty or the query matched nothing.
    Raises:
        ValueError -- if query is empty/whitespace-only.
    """
    if not query or not query.strip():
        raise ValueError("retrieve() requires a non-empty query")

    store = get_store()
    results = store.query(query, top_k=top_k)

    logger.info(f"retrieve('{query}') -> {len(results)} chunks")
    return results


if __name__ == "__main__":
    # Quick manual check: python -m knowledge.retrieval "your question here"
    # Requires that you've already indexed something (via knowledge.indexer
    # or the live watcher) -- otherwise this will just return an empty list.
    import sys

    logging.basicConfig(level=logging.INFO)

    if len(sys.argv) < 2:
        print('Usage: python -m knowledge.retrieval "your question"')
        sys.exit(1)

    question = " ".join(sys.argv[1:])
    chunks = retrieve(question)

    if not chunks:
        print("No results. Have you indexed a folder yet? Try:")
        print("  python -m knowledge.indexer /path/to/folder")
    else:
        print(f"\nTop {len(chunks)} results for: {question}\n")
        for c in chunks:
            preview = c.text[:150].replace("\n", " ")
            print(f"[{c.score:.3f}] {c.source_path} (chunk {c.chunk_index})")
            print(f"  {preview}...\n")