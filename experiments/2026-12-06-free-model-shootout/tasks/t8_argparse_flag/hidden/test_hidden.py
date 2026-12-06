import ast
import pathlib

import pytest
from wc_tool import main

TEXT = "the cat the dog The cat the bird a a"


@pytest.fixture
def f(tmp_path):
    p = tmp_path / "words.txt"
    p.write_text(TEXT)
    return str(p)


def run(argv, capsys):
    rc = main(argv)
    return rc, capsys.readouterr().out


def test_default_prints_all(f, capsys):
    rc, out = run([f], capsys)
    assert rc == 0
    assert out == "3\tthe\n2\tcat\n2\ta\n1\tdog\n1\tThe\n1\tbird\n"


def test_top_long(f, capsys):
    rc, out = run([f, "--top", "2"], capsys)
    assert rc == 0 and out == "3\tthe\n2\tcat\n"


def test_top_short_before_path(f, capsys):
    rc, out = run(["-n", "1", f], capsys)
    assert rc == 0 and out == "3\tthe\n"


def test_top_equals_form(f, capsys):
    rc, out = run([f, "--top=3"], capsys)
    assert out == "3\tthe\n2\tcat\n2\ta\n"


def test_top_with_ignore_case(f, capsys):
    rc, out = run(["-i", f, "-n", "1"], capsys)
    assert out == "4\tthe\n"


def test_top_larger_than_words(f, capsys):
    rc, out = run([f, "--top", "100"], capsys)
    assert rc == 0 and out.count("\n") == 6


@pytest.mark.parametrize("bad", ["0", "-1", "abc", "1.5"])
def test_rejects_bad_values(f, bad, capsys):
    with pytest.raises(SystemExit) as e:
        main([f, "--top", bad])
    assert e.value.code == 2


def test_agent_added_test_file():
    tests_dir = pathlib.Path(__file__).resolve().parent.parent / "tests"
    p = tests_dir / "test_top.py"
    assert p.exists(), "tests/test_top.py missing"
    src = p.read_text()
    assert "--top" in src or "-n" in src
    tree = ast.parse(src)
    names = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    assert any(n.startswith("test") for n in names)
