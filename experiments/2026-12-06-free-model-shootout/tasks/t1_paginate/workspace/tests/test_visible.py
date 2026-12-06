from pager import paginate


def test_first_page():
    assert paginate(list(range(5)), 1, 2)["items"] == [0, 1]
