"""Filesystem-backed media store.

A tiny, dependency-free abstraction over a directory tree. Callers deal only in
store-relative paths; the backend maps those onto the configured root and
refuses anything that would escape it. Swapping this for an object store later
means implementing the same handful of methods.
"""

from __future__ import annotations

import secrets
from pathlib import Path

from app.core.config import get_settings


class FileStorage:
    def __init__(self, root: str | Path):
        self.root = Path(root)

    def _resolve(self, rel_path: str) -> Path:
        # Reject absolute paths and any traversal outside the root.
        candidate = (self.root / rel_path).resolve()
        root = self.root.resolve()
        if root != candidate and root not in candidate.parents:
            raise ValueError("Path escapes the storage root.")
        return candidate

    def save(self, data: bytes, subdir: str, extension: str) -> str:
        """Write ``data`` under ``subdir`` with a random name; return the rel path."""

        ext = extension.lstrip(".")
        name = f"{secrets.token_hex(16)}.{ext}" if ext else secrets.token_hex(16)
        rel_path = f"{subdir.strip('/')}/{name}"
        target = self._resolve(rel_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return rel_path

    def write(self, rel_path: str, data: bytes) -> None:
        """Write ``data`` to an explicit relative path (used for derived files)."""

        target = self._resolve(rel_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def read(self, rel_path: str) -> bytes:
        return self._resolve(rel_path).read_bytes()

    def exists(self, rel_path: str) -> bool:
        return self._resolve(rel_path).exists()

    def full_path(self, rel_path: str) -> Path:
        return self._resolve(rel_path)

    def delete(self, rel_path: str) -> None:
        target = self._resolve(rel_path)
        target.unlink(missing_ok=True)


def get_storage() -> FileStorage:
    """Build a file store rooted at the configured media directory."""

    return FileStorage(get_settings().media_root)
