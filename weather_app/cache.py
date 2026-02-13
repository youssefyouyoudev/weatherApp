"""Simple JSON-based cache with TTL."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional


@dataclass
class CacheEntry:
    key: str
    data: Any
    timestamp: float


class WeatherCache:
    def __init__(self, path: Path, ttl_seconds: int = 600) -> None:
        self.path = path
        self.ttl_seconds = ttl_seconds
        self._store: Dict[str, CacheEntry] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return
        now = time.time()
        for key, value in raw.items():
            ts = float(value.get("timestamp", 0))
            data = value.get("data")
            if now - ts <= self.ttl_seconds:
                self._store[key] = CacheEntry(key=key, data=data, timestamp=ts)

    def _persist(self) -> None:
        payload = {
            key: {"data": entry.data, "timestamp": entry.timestamp}
            for key, entry in self._store.items()
        }
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError:
            # Fail silently if we cannot write; caching is best-effort.
            pass

    def get(self, key: str) -> Optional[Any]:
        now = time.time()
        entry = self._store.get(key)
        if not entry:
            return None
        if now - entry.timestamp > self.ttl_seconds:
            self._store.pop(key, None)
            self._persist()
            return None
        return entry.data

    def set(self, key: str, data: Any) -> None:
        self._store[key] = CacheEntry(key=key, data=data, timestamp=time.time())
        self._persist()

    def clear(self) -> None:
        self._store.clear()
        try:
            self.path.unlink(missing_ok=True)
        except OSError:
            pass
