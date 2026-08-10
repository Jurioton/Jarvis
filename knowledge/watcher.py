"""
knowledge/watcher.py

Watches the configured folders for file create/modify/delete events.
On any relevant event, calls the indexer pipeline (extract -> chunk ->
embed -> store) to keep the vector store in sync with the filesystem.

Only reacts to files whose extension is in config.allowed_extensions,
so irrelevant files (images, binaries, etc.) don't trigger work.
"""

import time
import logging
from pathlib import Path

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileSystemEvent

from knowledge.config import load_config, KnowledgeConfig
from knowledge.store import VectorStore
from knowledge.indexer import index_file, remove_file

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("knowledge.watcher")


class IndexEventHandler(FileSystemEventHandler):
    """Reacts to filesystem events for files with allowed extensions."""

    def __init__(self, config: KnowledgeConfig, store: VectorStore):
        super().__init__()
        self.config = config
        self.store = store

    def _is_relevant(self, path: str) -> bool:
        return Path(path).suffix in self.config.allowed_extensions

    def on_created(self, event: FileSystemEvent):
        if not event.is_directory and self._is_relevant(event.src_path):
            logger.info(f"File created: {event.src_path}")
            self._reindex(event.src_path)

    def on_modified(self, event: FileSystemEvent):
        if not event.is_directory and self._is_relevant(event.src_path):
            logger.info(f"File modified: {event.src_path}")
            self._reindex(event.src_path)

    def on_deleted(self, event: FileSystemEvent):
        if not event.is_directory and self._is_relevant(event.src_path):
            logger.info(f"File deleted: {event.src_path}")
            self._remove_from_index(event.src_path)

    def on_moved(self, event: FileSystemEvent):
        if not event.is_directory:
            if self._is_relevant(event.src_path):
                logger.info(f"File moved from: {event.src_path}")
                self._remove_from_index(event.src_path)
            if self._is_relevant(event.dest_path):
                logger.info(f"File moved to: {event.dest_path}")
                self._reindex(event.dest_path)

    def _reindex(self, path: str):
        count = index_file(Path(path), self.config, self.store)
        logger.info(f"  -> indexed {path}: {count} chunks")

    def _remove_from_index(self, path: str):
        remove_file(Path(path), self.store)
        logger.info(f"  -> removed from index: {path}")


def start_watching(config: KnowledgeConfig | None = None, store: VectorStore | None = None):
    """Starts watching all configured folders. Blocks until Ctrl+C."""
    if config is None:
        config = load_config()
    if store is None:
        store = VectorStore(config)

    event_handler = IndexEventHandler(config, store)
    observer = Observer()

    for folder in config.indexed_folders:
        observer.schedule(event_handler, str(folder), recursive=True)
        logger.info(f"Watching: {folder}")

    observer.start()
    logger.info("Watcher started. Press Ctrl+C to stop.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        logger.info("Watcher stopped.")
    observer.join()


if __name__ == "__main__":
    # Quick manual check: run `python -m knowledge.watcher`, then create/
    # edit/delete a file in one of your configured folders and watch the
    # logs. This is the fastest way to confirm the watcher actually sees
    # your filesystem.
    start_watching()