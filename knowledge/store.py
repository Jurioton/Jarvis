"""
knowledge/store.py

Embeds chunks and stores them in a local Chroma vector store. This is
the last stage of the indexing pipeline (extract -> chunk -> embed/store)
and also owns the retrieval query path.

Public functions:
    get_store(config) -> VectorStore
        Returns a VectorStore wrapping a persistent local Chroma
        collection, using the embedding model from config.

    VectorStore.add_chunks(chunks: list[Chunk]) -> None
        Embeds and upserts the given chunks into the collection.

    VectorStore.remove_source(source_path: str) -> None
        Deletes all chunks belonging to a given source file (used when
        a file is deleted or before re-indexing a modified file).

    VectorStore.query(query_text: str, top_k: int) -> list[Chunk]
        Embeds the query and returns the top_k most similar chunks,
        each with `score` populated (higher = more similar).
"""

import logging
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from shared.schema import Chunk
from knowledge.config import KnowledgeConfig, load_config

logger = logging.getLogger("knowledge.store")

_COLLECTION_NAME = "jarvis_knowledge"


class VectorStore:
    def __init__(self, config: KnowledgeConfig):
        self.config = config
        self._model = SentenceTransformer(config.embedding_model)
        self._client = chromadb.PersistentClient(path=str(config.chroma_dir))
        self._collection = self._client.get_or_create_collection(
            _COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(self, chunks: list[Chunk]) -> None:
        """Embeds and upserts chunks into the collection. No-op on empty list."""
        if not chunks:
            return

        ids = [f"{c.source_path}::{c.chunk_index}" for c in chunks]
        texts = [c.text for c in chunks]
        embeddings = self._model.encode(texts).tolist()
        metadatas = [{"source_path": c.source_path, "chunk_index": c.chunk_index} for c in chunks]

        self._collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )
        logger.info(f"Stored {len(chunks)} chunks (source: {chunks[0].source_path})")

    def remove_source(self, source_path: str) -> None:
        """Removes all chunks belonging to a given source file."""
        self._collection.delete(where={"source_path": source_path})
        logger.info(f"Removed all chunks for source: {source_path}")

    def query(self, query_text: str, top_k: int | None = None) -> list[Chunk]:
        """
        Returns the top_k most similar chunks to query_text.

        Output: list[Chunk], ordered most-similar first, with `score`
            populated (1.0 = identical, lower = less similar).
        """
        top_k = top_k or self.config.retrieval_top_k
        query_embedding = self._model.encode([query_text]).tolist()

        results = self._collection.query(
            query_embeddings=query_embedding,
            n_results=top_k,
        )

        chunks: list[Chunk] = []
        if not results["ids"] or not results["ids"][0]:
            return chunks

        for i in range(len(results["ids"][0])):
            metadata = results["metadatas"][0][i]
            distance = results["distances"][0][i]
            similarity = 1.0 - distance  # chroma default is cosine distance
            chunks.append(
                Chunk(
                    text=results["documents"][0][i],
                    source_path=metadata["source_path"],
                    chunk_index=metadata["chunk_index"],
                    score=similarity,
                )
            )
        return chunks


_store_instance: VectorStore | None = None


def get_store(config: KnowledgeConfig | None = None) -> VectorStore:
    """Returns a singleton VectorStore, creating it on first call."""
    global _store_instance
    if _store_instance is None:
        _store_instance = VectorStore(config or load_config())
    return _store_instance


if __name__ == "__main__":
    # Quick manual check: store a couple of fake chunks, then query them.
    logging.basicConfig(level=logging.INFO)

    test_config = load_config()
    store = VectorStore(test_config)

    sample_chunks = [
        Chunk(text="The cat sat on the mat.", source_path="test1.txt", chunk_index=0, score=0.0),
        Chunk(text="Python is a popular programming language.", source_path="test2.txt", chunk_index=0, score=0.0),
        Chunk(text="Dogs are loyal pets that many people love.", source_path="test3.txt", chunk_index=0, score=0.0),
    ]
    store.add_chunks(sample_chunks)

    results = store.query("Tell me about programming languages", top_k=2)
    print("\nQuery results for 'Tell me about programming languages':")
    for r in results:
        print(f"  [{r.score:.3f}] {r.source_path}: {r.text}")