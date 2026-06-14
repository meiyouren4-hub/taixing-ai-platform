"""Simple LRU cache for LLM responses."""
import hashlib
import json
import time
from collections import OrderedDict
from typing import Optional


class LRUCache:
    def __init__(self, max_size: int = 100):
        self._max_size = max_size
        self._store: OrderedDict[str, tuple[str, float]] = OrderedDict()

    def _make_key(self, question: str, context: str) -> str:
        raw = json.dumps({"q": question, "ctx": context}, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(self, question: str, context: str) -> Optional[str]:
        key = self._make_key(question, context)
        if key in self._store:
            value, _ = self._store.pop(key)
            self._store[key] = (value, time.time())
            return value
        return None

    def set(self, question: str, context: str, response: str):
        key = self._make_key(question, context)
        self._store[key] = (response, time.time())
        while len(self._store) > self._max_size:
            self._store.popitem(last=False)

    def clear(self):
        self._store.clear()

    @property
    def size(self) -> int:
        return len(self._store)


llm_cache = LRUCache(max_size=100)


def get_cached(question: str, context: str) -> Optional[str]:
    return llm_cache.get(question, context)


def set_cached(question: str, context: str, response: str):
    llm_cache.set(question, context, response)
