#!/usr/bin/env python3
"""Inject the "Make your own" widget into a single-file HTML artifact. Idempotent."""
import os, re, sys

BEGIN, END = "<!-- rta:begin -->", "<!-- rta:end -->"

def main():
    if len(sys.argv) != 2:
        sys.exit("usage: inject_remix.py artifact.html")
    path = sys.argv[1]
    widget = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "widget.html")).read().strip()
    html = open(path).read()
    html = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), "", html, flags=re.S)
    block = BEGIN + "\n" + widget + "\n" + END + "\n"
    i = html.lower().rfind("</body>")
    html = html[:i] + block + html[i:] if i != -1 else html + "\n" + block
    open(path, "w").write(html)
    print("widget injected into", path)

if __name__ == "__main__":
    main()
