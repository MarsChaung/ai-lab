#!/usr/bin/env python3
"""Inject the GitHub Pages -> Cloudflare Pages redirect snippet into ai-lab HTML files.

Shared by scripts/add_podcast.py (new publishes) and the one-off bulk run.
Idempotent: a file that already has the <!-- ailab-redirect --> block is left as is.
"""
import os
import re
import sys
from urllib.parse import quote

CF = "https://ai-lab-b6z.pages.dev"
START = "<!-- ailab-redirect -->"
END = "<!-- /ailab-redirect -->"

SCRIPT = (
    "<script>(function(){try{var h=location.hostname;"
    "if(/(^|\\.)github\\.io$/i.test(h)){var p=location.pathname;"
    "if(p===\"/ai-lab\"){p=\"/\";}else if(p.indexOf(\"/ai-lab/\")===0){p=p.slice(7);}"
    "location.replace(\"" + CF + "\"+p+location.search+location.hash);}}catch(e){}})();</script>"
)

BLOCK_RE = re.compile(re.escape(START) + r".*?" + re.escape(END) + r"\n?", re.S)
HEAD_RE = re.compile(r"<head\b[^>]*>", re.I)
HTML_RE = re.compile(r"<html\b[^>]*>", re.I)
CANON_RE = re.compile(r"<link\b[^>]*\brel\s*=\s*[\"']?canonical\b", re.I)


def canonical_url(rel_path):
    rel_path = rel_path.replace(os.sep, "/")
    if rel_path == "index.html":
        return CF + "/"
    if rel_path.endswith("/index.html"):
        rel_path = rel_path[: -len("index.html")]
    return CF + "/" + quote(rel_path)


def build_block(rel_path, add_canonical):
    parts = [START, SCRIPT]
    if add_canonical and rel_path and os.path.basename(rel_path) != "404.html":
        parts.append('<link rel="canonical" href="' + canonical_url(rel_path) + '">')
    parts.append(END)
    return "\n".join(parts) + "\n"


def inject(text, rel_path):
    """Return text with the redirect block inserted (unchanged if already present)."""
    if START in text and END in text:
        return text
    block = build_block(rel_path, not CANON_RE.search(text))
    m = HEAD_RE.search(text)
    if m is None:
        m = HTML_RE.search(text)
    if m is None:
        return block + text
    pos = m.end()
    return text[:pos] + "\n" + block.rstrip("\n") + text[pos:]


def inject_file(path, rel_path):
    with open(path, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8")
    new = inject(text, rel_path)
    if new != text:
        with open(path, "wb") as f:
            f.write(new.encode("utf-8"))
        return True
    return False


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    changed = 0
    total = 0
    for d, dirs, fs in os.walk(root):
        dirs[:] = [x for x in dirs if x != ".git"]
        for fn in fs:
            if fn.lower().endswith((".html", ".htm")):
                p = os.path.join(d, fn)
                total += 1
                if inject_file(p, os.path.relpath(p, root)):
                    changed += 1
    print(f"html files: {total}, changed: {changed}")


if __name__ == "__main__":
    main()
