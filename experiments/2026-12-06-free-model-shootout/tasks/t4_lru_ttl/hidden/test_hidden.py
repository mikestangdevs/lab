import pytest
from cache import TTLCache


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture
def clk():
    return Clock()


def test_missing_default(clk):
    c = TTLCache(2, 10, clock=clk)
    assert c.get("x") is None
    assert c.get("x", 5) == 5


def test_lru_eviction(clk):
    c = TTLCache(2, 100, clock=clk)
    c.put("a", 1)
    c.put("b", 2)
    assert c.get("a") == 1  # a is now MRU
    c.put("c", 3)
    assert "b" not in c
    assert c.get("a") == 1 and c.get("c") == 3


def test_contains_does_not_touch_recency(clk):
    c = TTLCache(2, 100, clock=clk)
    c.put("a", 1)
    c.put("b", 2)
    assert "a" in c
    c.put("c", 3)
    assert "a" not in c and "b" in c


def test_expiry_boundary(clk):
    c = TTLCache(3, 10, clock=clk)
    c.put("a", 1)
    clk.t += 9.999
    assert c.get("a") == 1
    clk.t += 0.001
    assert c.get("a") is None
    assert "a" not in c


def test_get_does_not_extend(clk):
    c = TTLCache(3, 10, clock=clk)
    c.put("a", 1)
    clk.t += 6
    assert c.get("a") == 1
    clk.t += 6
    assert c.get("a", "gone") == "gone"


def test_put_existing_resets_and_updates(clk):
    c = TTLCache(3, 10, clock=clk)
    c.put("a", 1)
    clk.t += 8
    c.put("a", 2)
    clk.t += 8
    assert c.get("a") == 2
    assert len(c) == 1


def test_put_existing_marks_mru(clk):
    c = TTLCache(2, 100, clock=clk)
    c.put("a", 1)
    c.put("b", 2)
    c.put("a", 11)
    c.put("c", 3)
    assert "b" not in c and c.get("a") == 11


def test_expired_dropped_before_lru_eviction(clk):
    c = TTLCache(2, 10, clock=clk)
    c.put("old", 1)
    clk.t += 5
    c.put("young", 2)
    c.get("old")
    clk.t += 6  # old expired, young alive; old was MRU before expiring
    c.put("new", 3)
    assert c.get("young") == 2
    assert c.get("new") == 3
    assert len(c) == 2


def test_len_counts_live_only(clk):
    c = TTLCache(5, 10, clock=clk)
    c.put("a", 1)
    clk.t += 5
    c.put("b", 2)
    assert len(c) == 2
    clk.t += 5
    assert len(c) == 1
    clk.t += 5
    assert len(c) == 0


def test_none_value_is_stored(clk):
    c = TTLCache(2, 10, clock=clk)
    c.put("n", None)
    assert "n" in c
    assert c.get("n", "default") is None


@pytest.mark.parametrize("cap,ttl", [(0, 1), (-1, 1), (1, 0), (1, -5), (2.5, 1)])
def test_invalid_args(cap, ttl):
    with pytest.raises(ValueError):
        TTLCache(cap, ttl, clock=lambda: 0)


def test_uses_given_clock_only(monkeypatch):
    import time

    def boom():
        raise AssertionError("time module used directly")

    monkeypatch.setattr(time, "monotonic", boom)
    monkeypatch.setattr(time, "time", boom)
    clk = Clock()
    c = TTLCache(2, 10, clock=clk)
    c.put("a", 1)
    assert c.get("a") == 1 and len(c) == 1 and "a" in c


def test_capacity_one(clk):
    c = TTLCache(1, 10, clock=clk)
    c.put("a", 1)
    c.put("b", 2)
    assert "a" not in c and c.get("b") == 2
