#!/usr/bin/env python3
"""Check the links and navbar shared with the history site (ssda-dsc-history).

1. Every link from a .qmd here to history.html#id or history-companion.html#id
   must point at an id that exists on the live history page.
2. The navbar menus in this repo's _quarto.yml must match the history repo's
   _quarto.yml (same menu names, same item labels, same order).

Network required. Run: python3 scripts/check_cross_site.py
Exit code 1 if anything is wrong. Not part of the render gate, because it
depends on another site being live.
"""
import re
import sys
import urllib.request
from pathlib import Path

import yaml

HIST = "https://ucla-data-science-center.github.io/ssda-dsc-history/"
HIST_YML = "https://raw.githubusercontent.com/ucla-data-science-center/ssda-dsc-history/main/_quarto.yml"
ROOT = Path(__file__).resolve().parent.parent


def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def menus(cfg):
    out = []
    for top in cfg["website"]["navbar"].get("left", []):
        items = [i.get("text") for i in top.get("menu", [])]
        out.append((top.get("text"), items))
    return out


def check_anchors():
    problems, pages = [], {}
    pat = re.compile(r"ssda-dsc-history/(history|history-companion)\.html#([A-Za-z0-9_\-:.]+)")
    for f in sorted(ROOT.glob("*.qmd")):
        for n, line in enumerate(f.read_text().splitlines(), 1):
            for page, anchor in pat.findall(line):
                if page not in pages:
                    pages[page] = get(f"{HIST}{page}.html")
                if f'id="{anchor}"' not in pages[page]:
                    problems.append(f"{f.name}:{n} -> {page}.html#{anchor} not found on the live page")
    return problems


def check_navbar():
    mine = yaml.safe_load((ROOT / "_quarto.yml").read_text())
    theirs = yaml.safe_load(get(HIST_YML))
    a, b = menus(mine), menus(theirs)
    if a == b:
        return []
    problems = []
    for (na, ia), (nb, ib) in zip(a, b):
        if na != nb:
            problems.append(f"menu name differs: '{na}' here, '{nb}' in history")
        for label in ia:
            if label not in ib:
                problems.append(f"menu '{na}': '{label}' is here and not in history")
        for label in ib:
            if label not in ia:
                problems.append(f"menu '{na}': '{label}' is in history and not here")
        if set(ia) == set(ib) and ia != ib:
            problems.append(f"menu '{na}': same items, different order")
    if len(a) != len(b):
        problems.append(f"{len(a)} menus here, {len(b)} in history")
    return problems


if __name__ == "__main__":
    bad = check_anchors() + check_navbar()
    for p in bad:
        print("PROBLEM:", p)
    print(f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)
