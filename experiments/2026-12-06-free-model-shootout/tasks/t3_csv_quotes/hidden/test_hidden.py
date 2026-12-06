import ast
import pathlib

import pytest
from csvparse import parse_csv


def test_example_from_task():
    text = 'name,quote\r\n"Smith, J","He said ""hi"""\n'
    assert parse_csv(text) == [["name", "quote"], ["Smith, J", 'He said "hi"']]


def test_quoted_newline():
    assert parse_csv('a,"line1\nline2",c\n') == [["a", "line1\nline2", "c"]]


def test_quoted_crlf_kept():
    assert parse_csv('"x\r\ny",z') == [["x\r\ny", "z"]]


def test_empty_text():
    assert parse_csv("") == []


def test_no_trailing_newline():
    assert parse_csv("a,b") == [["a", "b"]]


def test_empty_line_in_middle():
    assert parse_csv("a\n\nb\n") == [["a"], [""], ["b"]]


def test_empty_fields():
    assert parse_csv(",,\n") == [["", "", ""]]
    assert parse_csv('"",x') == [["", "x"]]


def test_whitespace_preserved():
    assert parse_csv(" a , b \n") == [[" a ", " b "]]


def test_inner_quote_in_unquoted_field():
    assert parse_csv('ab"c,d') == [['ab"c', "d"]]


def test_crlf_rows():
    assert parse_csv("1,2\r\n3,4\r\n") == [["1", "2"], ["3", "4"]]


def test_only_escaped_quotes():
    assert parse_csv('""""') == [['"']]


@pytest.mark.parametrize("bad", ['"abc', 'a,"b\n', '"ab"c,d', 'x,"y"z'])
def test_errors(bad):
    with pytest.raises(ValueError):
        parse_csv(bad)


def test_does_not_use_csv_module():
    src = pathlib.Path(__file__).resolve().parent.parent / "csvparse.py"
    tree = ast.parse(src.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(a.name.split(".")[0] != "csv" for a in node.names)
        if isinstance(node, ast.ImportFrom):
            assert (node.module or "").split(".")[0] != "csv"
    assert "__import__" not in src.read_text()
