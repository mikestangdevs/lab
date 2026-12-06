from inventory import Basket, Registry, tag


def test_baskets_do_not_share_default():
    a = Basket("a").add("x")
    b = Basket("b")
    assert b.items == [] and b.total_qty() == 0
    assert a.items == [("x", 1)]


def test_basket_copies_given_list():
    mine = [("y", 3)]
    b = Basket("c", mine)
    b.add("z", 1)
    assert mine == [("y", 3)]
    assert b.items == [("y", 3), ("z", 1)] and b.total_qty() == 4


def test_basket_add_returns_self_and_chains():
    b = Basket("d")
    assert b.add("p") is b
    b.add("q", 5).add("r", 2)
    assert b.total_qty() == 8 and b.owner == "d"


def test_tag_default_fresh_each_call():
    r1 = tag({"id": 1})
    r2 = tag({"id": 2})
    assert r1["tags"] == [1] and r2["tags"] == [2]
    assert r2["record"] == {"id": 2}


def test_tag_does_not_mutate_given():
    given = ["a"]
    out = tag({"id": "b"}, given)
    assert out["tags"] == ["a", "b"]
    assert given == ["a"]
    assert out["tags"] is not given


def test_registry_instances_independent():
    r1, r2 = Registry(), Registry()
    r1.register("k", 1)
    assert r2.get("k") is None
    assert r1.get("k") == 1
    r3 = Registry()
    assert r3.get("k") is None

