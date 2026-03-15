"""Document registry and lifecycle management for HWPX documents."""

import threading
import uuid
from pathlib import Path

from hwpx import HwpxDocument

from .path_utils import ensure_parent_exists, validate_path


class DocumentManager:
    """Manages open HWPX documents with thread-safe access."""

    def __init__(self, allowed_dirs: list[str] | None = None):
        self._documents: dict[str, HwpxDocument] = {}
        self._paths: dict[str, Path | None] = {}
        self._lock = threading.Lock()
        self._allowed_dirs = allowed_dirs

    def open_document(self, path: str) -> str:
        """Open a HWPX file and register it.

        Returns:
            doc_id for referencing the document.
        """
        resolved = validate_path(path, self._allowed_dirs)
        if not resolved.exists():
            raise FileNotFoundError(f"File not found: {resolved}")
        if not resolved.suffix.lower() == ".hwpx":
            raise ValueError(f"Not a .hwpx file: {resolved}")

        doc = HwpxDocument.open(str(resolved))
        doc_id = str(uuid.uuid4())[:8]

        with self._lock:
            self._documents[doc_id] = doc
            self._paths[doc_id] = resolved

        return doc_id

    def create_document(self, doc_id: str | None = None) -> str:
        """Create a new empty HWPX document.

        Returns:
            doc_id for referencing the document.
        """
        doc = HwpxDocument.new()
        if doc_id is None:
            doc_id = str(uuid.uuid4())[:8]

        with self._lock:
            if doc_id in self._documents:
                raise ValueError(f"Document ID already exists: {doc_id}")
            self._documents[doc_id] = doc
            self._paths[doc_id] = None

        return doc_id

    def get_document(self, doc_id: str) -> HwpxDocument:
        """Get a document by ID.

        Raises:
            KeyError: If doc_id is not found.
        """
        with self._lock:
            if doc_id not in self._documents:
                raise KeyError(
                    f"Document not found: {doc_id}. "
                    f"Open documents: {list(self._documents.keys())}"
                )
            return self._documents[doc_id]

    def save_document(self, doc_id: str, path: str | None = None) -> str:
        """Save a document to disk.

        Args:
            doc_id: Document identifier.
            path: Optional save path. Uses original path if None.

        Returns:
            The path the document was saved to.
        """
        doc = self.get_document(doc_id)

        with self._lock:
            original_path = self._paths[doc_id]

        if path is not None:
            save_path = validate_path(path, self._allowed_dirs)
        elif original_path is not None:
            save_path = original_path
        else:
            raise ValueError(
                "No path specified and document has no original path. "
                "Provide a path argument."
            )

        ensure_parent_exists(save_path)
        doc.save_to_path(str(save_path))

        with self._lock:
            self._paths[doc_id] = save_path

        return str(save_path)

    def close_document(self, doc_id: str) -> None:
        """Remove a document from the registry."""
        with self._lock:
            if doc_id not in self._documents:
                raise KeyError(f"Document not found: {doc_id}")
            del self._documents[doc_id]
            del self._paths[doc_id]

    def list_documents(self) -> dict[str, str | None]:
        """List all open documents.

        Returns:
            Dict mapping doc_id to file path (or None for unsaved documents).
        """
        with self._lock:
            return {
                doc_id: str(p) if p else None
                for doc_id, p in self._paths.items()
            }
