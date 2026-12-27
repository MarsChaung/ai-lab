#!/usr/bin/env python3
"""
add_podcast.py - add one daily/weekly visualization report (HTML) to the ai-lab site.

README
------
What it does:
  1. Copies the given HTML file into the folder for its report type:
       --type daily  -> podcast/daily_report/
       --type weekly -> podcast/weekly_report/
     The folder is created (with a .gitkeep) if it does not exist.
     The original ChatGPT filename is kept. If the filename contains no date
     (YYYYMMDD or YYYY-MM-DD), it is prefixed with YYYYMMDD_ taken from --date,
     e.g. ai_profit_test.html + --date 2026-12-15 -> 20261215_ai_profit_test.html.
     The copied file gets the GitHub Pages -> Cloudflare Pages redirect block in <head>
     (scripts/inject_redirect.py, idempotent).
     It also gets the shared bottom navigation block (上一集 / 下一集 / 同主題報告 /
     回到所有報告, rendered by assets/report-nav.js from podcasts.json;
     scripts/inject_report_nav.py, idempotent).
  2. Appends one card entry to podcasts.json (repo root), which index.html
     loads with fetch('./podcasts.json') to render the cards.

Existing reports in other podcast/<topic>/ folders are never moved or changed;
their old links keep working.

Usage (run from anywhere; the repo root is resolved from this script's location):
  python3 scripts/add_podcast.py \\
      --html /path/to/ai_shareholder_value_20261214.html \\
      --type daily \\
      --title "AI榮景的下一道考題：從算力、記憶體到企業應用的股東價值" \\
      --summary "OpenAI企業產品營收進度據報落後內部目標42%……" \\
      --category "產業分析" \\
      --date 2026-12-15 \\
      --tags "Oracle (ORCL),美光科技 (MU),OpenAI,AI基礎建設"

Options:
  --type daily|weekly   Required. Chooses the destination folder.
  --date YYYY-MM-DD     Required. Card publish date (shown as 發佈日期).
  --id ID               Optional card id. Default: derived from the destination
                        filename, e.g. ai_shareholder_value_20261214.html ->
                        ai-shareholder-value-20261214 (recent daily entries use
                        the filename stem with '_' replaced by '-'). If that id
                        is already used, '-2', '-3', ... is appended.
  --dry-run             Validate and print what would happen; write nothing.
  --repo DIR            Repo root (default: the parent folder of scripts/).

Safety (exit code 2 on refusal, nothing is changed):
  * Refuses if podcasts.json already has an entry with the same link.
  * If the destination file already exists with identical content, reuses it;
    if it exists with different content, refuses.
  * Validates --date as YYYY-MM-DD and that the source is an .html file.
  * Does NOT run git; commit/push is left to the caller.
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inject_redirect import inject as inject_redirect, inject_file  # noqa: E402
from inject_report_nav import inject as inject_nav, inject_file as inject_nav_file  # noqa: E402

TYPE_FOLDERS = {"daily": "daily_report", "weekly": "weekly_report"}
DATE_IN_NAME = re.compile(r"(?<!\d)\d{4}[-_]\d{2}[-_]\d{2}(?!\d)|(?<!\d)\d{8}(?!\d)")


def fail(msg, code=2):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(code)


def target_filename(filename, date):
    if DATE_IN_NAME.search(filename):
        return filename
    return f"{date.replace('-', '')}_{filename}"


def derive_id(filename):
    stem = os.path.splitext(filename)[0]
    slug = re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")
    return slug or "podcast"


def unique_id(base, existing):
    if base not in existing:
        return base
    n = 2
    while f"{base}-{n}" in existing:
        n += 1
    return f"{base}-{n}"


def main():
    ap = argparse.ArgumentParser(description="Add a daily/weekly visualization report to podcasts.json")
    ap.add_argument("--html", required=True, help="path to the report HTML file")
    ap.add_argument("--type", required=True, choices=sorted(TYPE_FOLDERS), help="daily or weekly")
    ap.add_argument("--title", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--category", required=True)
    ap.add_argument("--date", required=True, help="YYYY-MM-DD (card publish date)")
    ap.add_argument("--tags", default="", help="comma-separated tags (full-width '，' also accepted)")
    ap.add_argument("--id", default=None, help="optional explicit card id")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    a = ap.parse_args()

    repo = os.path.abspath(a.repo)
    json_path = os.path.join(repo, "podcasts.json")
    if not os.path.isfile(json_path):
        fail(f"podcasts.json not found in {repo}")
    if not os.path.isfile(a.html):
        fail(f"HTML file not found: {a.html}")
    src_name = os.path.basename(a.html)
    if not src_name.lower().endswith(".html"):
        fail(f"not an .html file: {src_name}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.date):
        fail(f"invalid date {a.date!r}; expected YYYY-MM-DD")
    try:
        dt.date.fromisoformat(a.date)
    except ValueError:
        fail(f"invalid date {a.date!r}; expected YYYY-MM-DD")

    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        fail("podcasts.json is not a JSON array")

    folder = TYPE_FOLDERS[a.type]
    filename = target_filename(src_name, a.date)
    link = f"./podcast/{folder}/{filename}"
    if any(e.get("link") == link for e in data):
        fail(f"duplicate: an entry with link {link} already exists; nothing changed")

    dest_dir = os.path.join(repo, "podcast", folder)
    dest = os.path.join(dest_dir, filename)
    copy_needed = True
    if os.path.exists(dest):
        same = os.path.abspath(a.html) == os.path.abspath(dest)
        if not same:
            with open(a.html, "rb") as f1, open(dest, "rb") as f2:
                same = f1.read() == f2.read()
        if not same and os.path.abspath(a.html) != os.path.abspath(dest):
            # dest may already carry the GitHub->Cloudflare redirect block; compare against the
            # source with that block injected
            with open(a.html, encoding="utf-8") as f1, open(dest, encoding="utf-8") as f2:
                same = inject_nav(inject_redirect(f1.read(), os.path.relpath(dest, repo))) == f2.read()
        if same:
            copy_needed = False
        else:
            fail(f"destination file already exists with different content: {dest}; nothing changed")

    ids = {e.get("id") for e in data}
    if a.id:
        if a.id in ids:
            fail(f"id {a.id!r} already exists; nothing changed")
        new_id = a.id
    else:
        new_id = unique_id(derive_id(filename), ids)

    tags = [t.strip() for t in re.split(r"[,，]", a.tags) if t.strip()]
    entry = {
        "id": new_id,
        "title": a.title,
        "summary": a.summary,
        "link": link,
        "category": a.category,
        "date": a.date,
        "tags": tags,
    }

    if filename != src_name:
        print(f"NOTE: filename has no date; using {filename}")

    if a.dry_run:
        if not os.path.isdir(dest_dir):
            print(f"[dry-run] would create {dest_dir} (with .gitkeep)")
        print("[dry-run] would " + (f"copy {a.html} -> {dest}" if copy_needed else f"reuse existing {dest}"))
        print("[dry-run] would ensure GitHub->Cloudflare redirect block in " + dest)
        print("[dry-run] would ensure bottom report navigation block in " + dest)
        print("[dry-run] would append to podcasts.json:")
        print(json.dumps(entry, ensure_ascii=False, indent=2))
        return

    if not os.path.isdir(dest_dir):
        os.makedirs(dest_dir)
        open(os.path.join(dest_dir, ".gitkeep"), "a").close()
    if copy_needed:
        shutil.copy2(a.html, dest)
    # add the GitHub Pages -> Cloudflare Pages redirect (idempotent)
    if inject_file(dest, os.path.relpath(dest, repo)):
        print(f"OK: added GitHub->Cloudflare redirect to {dest}")
    # add the shared bottom report navigation (上一集 / 下一集 / 同主題報告), idempotent
    if inject_nav_file(dest):
        print(f"OK: added report navigation to {dest}")
    data.append(entry)
    tmp = json_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, json_path)
    print(f"OK: {'copied' if copy_needed else 'reused'} {dest}")
    print(f"OK: appended id={new_id} link={link} (total {len(data)} entries)")


if __name__ == "__main__":
    main()
