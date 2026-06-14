"""Tests for LRU cache."""
from app.core.cache import LRUCache, get_cached, set_cached, llm_cache


class TestLRUCache:
    def test_get_missing(self):
        c = LRUCache(max_size=10)
        assert c.get("question?", "context") is None

    def test_set_and_get(self):
        c = LRUCache(max_size=10)
        c.set("q1", "ctx1", "response1")
        assert c.get("q1", "ctx1") == "response1"

    def test_eviction(self):
        c = LRUCache(max_size=2)
        c.set("q1", "c1", "r1")
        c.set("q2", "c2", "r2")
        c.set("q3", "c3", "r3")  # should evict q1
        assert c.get("q1", "c1") is None
        assert c.get("q2", "c2") == "r2"
        assert c.get("q3", "c3") == "r3"

    def test_different_keys(self):
        c = LRUCache(max_size=10)
        c.set("q1", "ctx1", "r1")
        assert c.get("q2", "ctx1") is None  # different question
        assert c.get("q1", "ctx2") is None  # different context

    def test_clear(self):
        c = LRUCache(max_size=10)
        c.set("q1", "c1", "r1")
        c.clear()
        assert c.get("q1", "c1") is None
        assert c.size == 0

    def test_global_cache(self):
        set_cached("global_q", "global_ctx", "global_r")
        assert get_cached("global_q", "global_ctx") == "global_r"
        llm_cache.clear()
        assert get_cached("global_q", "global_ctx") is None
