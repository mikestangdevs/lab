import argparse
import sys
from collections import Counter


def top_words(text, ignore_case=False):
    words = text.split()
    if ignore_case:
        words = [w.lower() for w in words]
    return Counter(words).most_common()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="wc_tool", description="Count words in a file.")
    parser.add_argument("path")
    parser.add_argument("-i", "--ignore-case", action="store_true")
    args = parser.parse_args(argv)
    with open(args.path, encoding="utf-8") as f:
        text = f.read()
    for word, n in top_words(text, args.ignore_case):
        print(f"{n}\t{word}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
