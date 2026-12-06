import pytest
from duration import parse_duration


@pytest.mark.parametrize("text,expected", [
    ("1h30m", 5400), ("45s", 45), ("2d", 172800), ("0s", 0), ("1H5M10S", 3910),
    ("1d2s", 86402), (" 1h 30m ", 5400), ("90", 90), ("  7 ", 7), ("0", 0),
    ("1d1h1m1s", 90061), ("100m", 6000), ("10h\t5s", 36005), ("3D", 259200),
])
def test_valid(text, expected):
    result = parse_duration(text)
    assert result == expected
    assert type(result) is int


@pytest.mark.parametrize("text", [
    "", "   ", "5x", "h", "1hm", "1h1h", "30m1h", "1s1m", "-5s", "+5s", "1.5h",
    "1 h", "1h30", "1h,30m", "abc", "1h 30", "1w", "5s-",
])
def test_invalid(text):
    with pytest.raises(ValueError):
        parse_duration(text)
