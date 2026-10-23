"""
FileStore — JSON file-based persistence layer.

Each entity type (users, teams, boards, tasks) is stored in its own JSON file
inside the `db/` directory. All reads load the file fresh; all writes atomically
replace the file so concurrent use (single-process) is safe.
"""
import json
import os
import threading
from pathlib import Path
from django.conf import settings

_locks: dict[str, threading.Lock] = {}
_global_lock = threading.Lock()


def _get_lock(name: str) -> threading.Lock:
    with _global_lock:
        if name not in _locks:
            _locks[name] = threading.Lock()
        return _locks[name]


def _path(filename: str) -> Path:
    return settings.DB_DIR / filename


def load(filename: str) -> dict | list:
    """Load JSON from db/<filename>. Returns empty dict if file missing."""
    p = _path(filename)
    if not p.exists():
        return {}
    with open(p, 'r', encoding='utf-8') as f:
        return json.load(f)


def save(filename: str, data: dict | list) -> None:
    """Atomically write data as JSON to db/<filename>."""
    p = _path(filename)
    tmp = p.with_suffix('.tmp')
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, default=str)
    os.replace(tmp, p)


class FileStore:
    """
    Thread-safe key-value store backed by a single JSON file.
    Keys are entity IDs (strings); values are dicts.
    """

    def __init__(self, filename: str):
        self.filename = filename
        self._lock = _get_lock(filename)

    # ------------------------------------------------------------------
    # Low-level helpers
    # ------------------------------------------------------------------

    def _load(self) -> dict:
        return load(self.filename)

    def _save(self, data: dict) -> None:
        save(self.filename, data)

    # ------------------------------------------------------------------
    # Public CRUD
    # ------------------------------------------------------------------

    def get(self, entity_id: str) -> dict | None:
        with self._lock:
            return self._load().get(entity_id)

    def get_all(self) -> dict:
        with self._lock:
            return self._load()

    def put(self, entity_id: str, entity: dict) -> None:
        with self._lock:
            data = self._load()
            data[entity_id] = entity
            self._save(data)

    def delete(self, entity_id: str) -> bool:
        with self._lock:
            data = self._load()
            if entity_id not in data:
                return False
            del data[entity_id]
            self._save(data)
            return True

    def exists_by_field(self, field: str, value: str) -> bool:
        """Return True if any entity has entity[field] == value."""
        with self._lock:
            return any(
                v.get(field) == value
                for v in self._load().values()
            )

    def find_by_field(self, field: str, value: str) -> dict | None:
        """Return the first entity where entity[field] == value, or None."""
        with self._lock:
            for entity in self._load().values():
                if entity.get(field) == value:
                    return entity
            return None
