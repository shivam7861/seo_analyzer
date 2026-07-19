"""
Simple in-memory cache with TTL (time-to-live).
Swap this for Redis in production: pip install redis
"""

import time
from typing import Any


class SimpleCache:
    def __init__(self):
        self._store: dict[str, dict] = {}

    def get(self, key: str) -> Any:
        entry = self._store.get(key)
        if not entry:
            return None
        if time.time() > entry["expires_at"]:
            del self._store[key]
            return None
        return entry["value"]

    def set(self, key: str, value: Any, ttl: int = 3600):
        self._store[key] = {
            "value": value,
            "expires_at": time.time() + ttl,
        }

    def delete(self, key: str):
        self._store.pop(key, None)

    def clear(self):
        self._store.clear()

    def stats(self) -> dict:
        now = time.time()
        active = sum(1 for v in self._store.values() if v["expires_at"] > now)
        return {"total_keys": len(self._store), "active_keys": active}
