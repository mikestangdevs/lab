import pytest
from pager import paginate

DATA = list(range(1, 24))  # 23 items


def test_first_page_items():
    assert paginate(DATA, 1, 10)["items"] == list(range(1, 11))


def test_last_partial_page():
    r = paginate(DATA, 3, 10)
    assert r["items"] == [21, 22, 23]
    assert r["has_next"] is False
    assert r["has_prev"] is True


def test_total_pages_counts_partial():
    assert paginate(DATA, 1, 10)["total_pages"] == 3
    assert paginate(list(range(20)), 1, 10)["total_pages"] == 2
    assert paginate(list(range(21)), 1, 10)["total_pages"] == 3


def test_empty():
    r = paginate([], 1, 10)
    assert r["items"] == [] and r["total_pages"] == 0
    assert r["has_next"] is False and r["has_prev"] is False


def test_flags_first_page():
    r = paginate(DATA, 1, 10)
    assert r["has_prev"] is False and r["has_next"] is True


def test_past_end_is_empty():
    r = paginate(DATA, 7, 10)
    assert r["items"] == [] and r["has_next"] is False and r["page"] == 7


def test_keys_and_echo():
    r = paginate(DATA, 2, 5)
    assert set(r) == {"items", "page", "per_page", "total_pages", "has_next", "has_prev"}
    assert r["page"] == 2 and r["per_page"] == 5 and r["items"] == [6, 7, 8, 9, 10]


@pytest.mark.parametrize("page,per", [(0, 10), (-1, 10), (1, 0), (1, -3)])
def test_invalid(page, per):
    with pytest.raises(ValueError):
        paginate(DATA, page, per)


def test_works_on_tuple_and_returns_list():
    r = paginate(tuple(range(7)), 2, 3)
    assert r["items"] == [3, 4, 5] and isinstance(r["items"], list)
