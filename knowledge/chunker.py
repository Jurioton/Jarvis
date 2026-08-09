"""
knowledge/chunker.py

Splits extracted text into overlapping chunks sized for embedding.

Public function:
    chunk_text(text: str, source_path: str, chunk_size: int, chunk_overlap: int) -> list[Chunk]
        Input: the full extracted text of a document, its source path,
               and chunking parameters (from config).
        Output: a list of Chunk objects (shared schema type), each with
               text, source_path, chunk_index, and a placeholder score
               of 0.0 (score is only meaningful after retrieval).
"""

from shared.schema import Chunk


def _split_into_words(text: str) -> list[str]:
    # Word-based splitting keeps chunk boundaries readable and is good
    # enough for v1. A token-based splitter (tiktoken etc.) can replace
    # this later without changing the function's interface.
    return text.split()


def chunk_text(
    text: str,
    source_path: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> list[Chunk]:
    """
    Splits text into overlapping word-based chunks.

    Input:
        text -- the full extracted text of a document.
        source_path -- path of the file this text came from (stored on
            each chunk so retrieval results can be traced back).
        chunk_size -- approx words per chunk.
        chunk_overlap -- words shared between consecutive chunks, so
            content near a boundary isn't lost from context.
    Output:
        list[Chunk] -- ordered chunks, chunk_index starting at 0.
    """
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    words = _split_into_words(text)
    if not words:
        return []

    chunks: list[Chunk] = []
    step = chunk_size - chunk_overlap
    index = 0

    for start in range(0, len(words), step):
        piece_words = words[start:start + chunk_size]
        if not piece_words:
            break
        chunk_str = " ".join(piece_words)
        chunks.append(
            Chunk(
                text=chunk_str,
                source_path=source_path,
                chunk_index=index,
                score=0.0,
            )
        )
        index += 1
        if start + chunk_size >= len(words):
            break

    return chunks


if __name__ == "__main__":
    # Quick manual check: chunk a small sample and print the pieces.
    sample = " ".join(f"word{i}" for i in range(1, 1301))  # ~1300 words
    result = chunk_text(sample, source_path="sample.txt", chunk_size=500, chunk_overlap=50)
    print(f"Produced {len(result)} chunks from 1300 words")
    for c in result:
        first_word = c.text.split()[0]
        last_word = c.text.split()[-1]
        print(f"  chunk {c.chunk_index}: {first_word} ... {last_word} ({len(c.text.split())} words)")