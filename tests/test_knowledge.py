"""
tests/test_knowledge.py

Tests for the parts of the Knowledge Layer that don't require network
access or a downloaded embedding model: chunker.py and extractors.py.

Run with: pytest tests/test_knowledge.py -v

(store.py and retrieval.py need the real sentence-transformers model
downloaded, so they're better covered by the manual self-test scripts
--  python -m knowledge.store  --  once you have internet, rather than
here. If you want fully automated coverage for those too later, we can
add a fixture that mocks SentenceTransformer.encode() instead of
hitting the real model.)
"""

import pytest
from pathlib import Path

from knowledge.chunker import chunk_text
from knowledge.extractors import extract_text
from shared.schema import Chunk


# ---------------------------------------------------------------------------
# chunk_text()
# ---------------------------------------------------------------------------

class TestChunkText:

    def test_empty_text_returns_empty_list(self):
        assert chunk_text("", source_path="empty.txt") == []

    def test_whitespace_only_returns_empty_list(self):
        assert chunk_text("   \n\t  ", source_path="empty.txt") == []

    def test_short_text_produces_one_chunk(self):
        text = "just a few words here"
        result = chunk_text(text, source_path="short.txt", chunk_size=500, chunk_overlap=50)
        assert len(result) == 1
        assert result[0].text == text
        assert result[0].chunk_index == 0

    def test_long_text_produces_multiple_chunks(self):
        # 1300 words, chunk_size=500 -> should produce 3 chunks
        text = " ".join(f"word{i}" for i in range(1, 1301))
        result = chunk_text(text, source_path="long.txt", chunk_size=500, chunk_overlap=50)
        assert len(result) == 3

    def test_chunk_indices_are_sequential(self):
        text = " ".join(f"word{i}" for i in range(1, 1301))
        result = chunk_text(text, source_path="long.txt", chunk_size=500, chunk_overlap=50)
        assert [c.chunk_index for c in result] == [0, 1, 2]

    def test_consecutive_chunks_actually_overlap(self):
        text = " ".join(f"word{i}" for i in range(1, 1301))
        result = chunk_text(text, source_path="long.txt", chunk_size=500, chunk_overlap=50)
        first_words = set(result[0].text.split())
        second_words = set(result[1].text.split())
        overlap = first_words & second_words
        assert len(overlap) == 50

    def test_source_path_is_preserved_on_every_chunk(self):
        text = " ".join(f"word{i}" for i in range(1, 1301))
        result = chunk_text(text, source_path="my_doc.pdf", chunk_size=500, chunk_overlap=50)
        assert all(c.source_path == "my_doc.pdf" for c in result)

    def test_overlap_must_be_smaller_than_chunk_size(self):
        with pytest.raises(ValueError):
            chunk_text("some text", source_path="x.txt", chunk_size=100, chunk_overlap=100)

    def test_returns_chunk_objects(self):
        result = chunk_text("hello world", source_path="x.txt")
        assert all(isinstance(c, Chunk) for c in result)


# ---------------------------------------------------------------------------
# extract_text()
# ---------------------------------------------------------------------------

class TestExtractText:

    def test_extracts_plain_txt_file(self, tmp_path):
        file_path = tmp_path / "sample.txt"
        file_path.write_text("Hello from a test file.")
        result = extract_text(file_path)
        assert result == "Hello from a test file."

    def test_extracts_markdown_file(self, tmp_path):
        file_path = tmp_path / "sample.md"
        file_path.write_text("# Heading\n\nSome content.")
        result = extract_text(file_path)
        assert "Heading" in result
        assert "Some content." in result

    def test_unsupported_extension_raises_value_error(self, tmp_path):
        file_path = tmp_path / "sample.xyz"
        file_path.write_text("irrelevant")
        with pytest.raises(ValueError):
            extract_text(file_path)

    def test_missing_file_raises_runtime_error(self, tmp_path):
        missing_path = tmp_path / "does_not_exist.txt"
        # extract_text() wraps every extractor error (including a
        # missing file) into RuntimeError, per its own docstring --
        # this is consistent, deliberate behavior, not a leak of the
        # underlying FileNotFoundError.
        with pytest.raises(RuntimeError):
            extract_text(missing_path)

    def test_extracted_text_is_a_string(self, tmp_path):
        file_path = tmp_path / "sample.txt"
        file_path.write_text("content")
        assert isinstance(extract_text(file_path), str)


if __name__ == "__main__":
    import sys
    sys.exit(pytest.main([__file__, "-v"]))