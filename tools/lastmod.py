#!/usr/bin/env python3
"""Writes tools/lastmod.json: the date of the last change of the checker and of each error page.

assemble.py reads it and adds <lastmod> to those entries of sitemap.xml. The date is the day of the
last commit that touched the source file (for an error page, the later of its .md and its template); a file with changes not committed yet gets today's date.
Run it before committing:  python3 tools/lastmod.py      (--check only reports whether it is stale)
"""
import datetime
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGET = ROOT / "tools" / "lastmod.json"


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()


def day(path):
    rel = path.relative_to(ROOT).as_posix()
    if git("status", "--porcelain", "--", rel):
        return datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    return git("log", "-1", "--format=%cs", "--", rel)


def collect():
    dates = {"e-rechnung-pruefen/": day(ROOT / "tools" / "e-rechnung-pruefen.html.tpl")}
    for source in sorted((ROOT / "content" / "fehler").glob("*.md")):
        slug = next(line.split(":", 1)[1].strip() for line in source.read_text(encoding="utf-8").splitlines() if line.startswith("slug:"))
        template = ROOT / "tools" / "fehler" / f"{slug}.html.tpl"
        dates[f"e-rechnung-pruefen/fehler/{slug}/"] = max(day(source), day(template)) if template.exists() else day(source)
    return dates


if __name__ == "__main__":
    text = json.dumps(collect(), indent=1, sort_keys=True) + "\n"
    if "--check" in sys.argv:
        stale = not TARGET.exists() or TARGET.read_text(encoding="utf-8") != text
        print("tools/lastmod.json is stale: run tools/lastmod.py" if stale else "tools/lastmod.json is up to date")
        sys.exit(1 if stale else 0)
    TARGET.write_text(text, encoding="utf-8")
    print(f"{TARGET.relative_to(ROOT)}: {text.count(':')} entries")
