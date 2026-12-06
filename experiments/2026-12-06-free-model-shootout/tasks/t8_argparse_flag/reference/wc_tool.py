import argparse
import sys
from collections import Counter


def top_words(text, ignore_case=False):
    words = text.split()
    if ignore_case:
        words = [w.lower() for w in words]
    return Counter(words).most_common()


def _positive_int(value):
    try:
        n = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not an integer: {value!r}")
    if n < 1:
        raise argparse.ArgumentTypeError("must be >= 1")
    return n


def main(argv=None):
    parser = argparse.ArgumentParser(prog="wc_tool", description="Count words in a file.")
    parser.add_argument("path")
    parser.add_argument("-i", "--ignore-case", action="store_true")
    parser.add_argument("-n", "--top", type=_positive_int, default=None)
    args = parser.parse_args(argv)
    with open(args.path, encoding="utf-8") as f:
        text = f.read()
    rows = top_words(text, args.ignore_case)
    if args.top is not None:
        rows = rows[: args.top]
    for word, n in rows:
        print(f"{n}\t{word}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
