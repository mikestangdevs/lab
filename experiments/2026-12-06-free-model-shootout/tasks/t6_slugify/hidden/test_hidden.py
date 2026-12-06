import pytest
from slug import slugify


@pytest.mark.parametrize("text,expected", [
    ("Hello, World!", "hello-world"),
    ("Crème Brûlée!", "creme-brulee"),
    ("Straße 5", "strasse-5"),
    ("Ærøskøbing", "aeroskobing"),
    ("Łódź", "lodz"),
    ("Đuro", "duro"),
    ("don't stop", "dont-stop"),
    ("it\u2019s here", "its-here"),
    ("  --Already--slugged--  ", "already-slugged"),
    ("C++ & Python 3.12", "c-python-3-12"),
    ("日本語", ""),
    ("a★b", "ab"),
    ("日本 test", "test"),
    ("", ""),
    ("\ufb01le name", "file-name"),
    ("ÀÉÎÕÜ", "aeiou"),
])
def test_basic(text, expected):
    assert slugify(text) == expected


def test_separator():
    assert slugify("Hello World", separator="_") == "hello_world"
    assert slugify("a-b c", separator="_") == "a_b_c"
    assert slugify("  x  ", separator=".") == "x"


@pytest.mark.parametrize("n,expected", [
    (19, "the-quick-brown-fox"),
    (50, "the-quick-brown-fox"),
    (15, "the-quick-brown"),
    (14, "the-quick"),
    (9, "the-quick"),
    (8, "the"),
    (3, "the"),
    (2, "th"),
])
def test_max_length(n, expected):
    assert slugify("The quick brown fox", max_length=n) == expected


def test_max_length_long_first_word():
    assert slugify("supercalifragilistic word", max_length=5) == "super"


def test_max_length_with_custom_separator():
    assert slugify("one two three", max_length=8, separator="_") == "one_two"


def test_never_ends_with_separator():
    for n in range(1, 25):
        s = slugify("ab cd ef gh ij kl", max_length=n)
        assert len(s) <= n
        assert not s.endswith("-") and not s.startswith("-")
