from inventory import Basket


def test_basket_add():
    b = Basket("ann").add("apple", 2)
    assert b.total_qty() == 2
