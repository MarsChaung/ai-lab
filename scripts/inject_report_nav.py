#!/usr/bin/env python3
"""Inject the shared bottom report navigation (assets/report-nav.js) into ai-lab report pages.

A report page is any HTML file listed in podcasts.json (links like ./podcast/<folder>/x.html).
Idempotent: a file that already has the <!-- ailab-report-nav --> block is left unchanged.
The block is inserted just before the last </body> (or appended if there is none).

Usage:
  python3 scripts/inject_report_nav.py            # bulk: all report pages in podcasts.json
  python3 scripts/inject_report_nav.py FILE ...   # specific files
Shared by scripts/add_podcast.py so new publishes get the block automatically.
"""
import json
import os
import re
import sys

START = "<!-- ailab-report-nav -->"
END = "<!-- /ailab-report-nav -->"
SRC = "/assets/report-nav.js"
BLOCK = START + '\n<script src="' + SRC + '" defer></script>\n' + END + "\n"
BODY_CLOSE_RE = re.compile(r"</body\s*>", re.I)


def inject(text):
    """Return text with the nav block inserted (unchanged if already present)."""
    if START in text or SRC in text:
        return text
    matches = list(BODY_CLOSE_RE.finditer(text))
    if not matches:
        sep = "" if text.endswith("\n") else "\n"
        return text + sep + BLOCK
    pos = matches[-1].start()
    prefix = text[:pos]
    if prefix and not prefix.endswith("\n"):
        prefix += "\n"
    return prefix + BLOCK + text[pos:]


def inject_file(path):
    with open(path, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8")
    new = inject(text)
    if new != text:
        with open(path, "wb") as f:
            f.write(new.encode("utf-8"))
        return True
    return False


def report_files(root):
    with open(os.path.join(root, "podcasts.json"), encoding="utf-8") as f:
        data = json.load(f)
    out = []
    for e in data:
        link = e.get("link", "")
        rel = link[2:] if link.startswith("./") else link.lstrip("/")
        out.append(os.path.join(root, rel))
    return out


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    files = sys.argv[1:] or report_files(root)
    changed = missing = 0
    for p in files:
        if not os.path.isfile(p):
            missing += 1
            print("MISSING:", p)
            continue
        if inject_file(p):
            changed += 1
    print(f"report files: {len(files)}, changed: {changed}, missing: {missing}")


if __name__ == "__main__":
    main()
