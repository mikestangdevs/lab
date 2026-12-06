from csvparse import parse_csv


def test_simple():
    assert parse_csv("a,b\n1,2\n") == [["a", "b"], ["1", "2"]]
