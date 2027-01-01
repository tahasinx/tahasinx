#!/usr/bin/env python3
"""Builds dark_mode.svg and light_mode.svg, the terminal-style card in README.md.

Run: python3 scripts/build_card.py   (standard library only)
Edit rows() to change the text. Set GITHUB_TOKEN to avoid API rate limits.
"""
import json
import os
import urllib.request
from datetime import date
from html import escape
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER = "tahasinx"
CAREER_START = date(2016, 2, 1)

COLS = 58           # characters per line in the info column
CHAR, LEADING = 8.4, 20
ART_CHAR, ART_LEADING, ART_SIZE = 3.1, 5.1, 5.2
PAD, GAP = 24, 28

THEMES = {
    "dark": {
        "bg": "#161b22", "text": "#e6edf3", "key": "#ffa657", "value": "#a5d6ff", "dots": "#56606d",
        "inks": {"y": "#ffcf66", "b": "#6a95ff", "w": "#ffffff", "g": "#7d8590", "s": "#8f9bc4"},
    },
    "light": {
        "bg": "#f6f8fa", "text": "#1f2328", "key": "#953800", "value": "#0a3069", "dots": "#b4bfca",
        "inks": {"y": "#c98a12", "b": "#2f56a8", "w": "#8c959f", "g": "#57606a", "s": "#7480ad", "k": "#1f2328"},
    },
}


def api(path):
    request = urllib.request.Request(f"https://api.github.com/{path}", headers={"User-Agent": "profile-card"})
    if token := os.environ.get("GITHUB_TOKEN"):
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def stats():
    """Public figures only. An API error stops the run, so the old card stays in place."""
    commits = api(f"search/commits?q=author:{USER}&per_page=1")
    if commits["incomplete_results"]:
        raise RuntimeError("GitHub returned an incomplete commit count")
    return {"repos": api(f"users/{USER}")["public_repos"], "commits": commits["total_count"]}


def uptime(today):
    months = (today.year - CAREER_START.year) * 12 + today.month - CAREER_START.month
    years, rest = divmod(months, 12)
    text = f"{years} years"
    return f"{text}, {rest} month{'s' if rest > 1 else ''}" if rest else text


def rows(s):
    """(title,) or (key, value) or (key, value, key, value) or None for a gap."""
    return [
        ("tahasin@islam",),
        ("Role", "Senior Full-Stack Software Engineer"),
        ("Host", "Dhaka, Bangladesh"),
        ("Uptime", f"{uptime(date.today())} in software"),
        ("Kernel", "Architecture, product engineering"),
        None,
        ("Languages.Code", "PHP, C#, TypeScript, Python"),
        ("Languages.Stack", "Laravel, .NET, Node.js, Next.js, React"),
        ("Languages.Data", "PostgreSQL, SQL Server"),
        None,
        ("Projects",),
        ("Karkhana.ERP", "Manufacturing, order to ledger"),
        ("Garments.Floor", "Live production floor tracking"),
        ("Carbon.Ledger", "Energy and emissions statements"),
        ("Loading.Bay", "Warehouse picking and dispatch"),
        ("Sharp.Eye", "Visual quality inspection"),
        ("Paper.Tray", "Invoice reading from photo or PDF"),
        None,
        ("Contact",),
        ("Website", "tahasinx.github.io"),
        ("LinkedIn", "linkedin.com/in/tahasinx"),
        None,
        ("GitHub",),
        ("Repos.Public", f"{s['repos']:,}", "Commits.Public", f"{s['commits']:,}"),
    ]


def span(kind, text):
    return f'<tspan class="{kind}">{escape(text)}</tspan>'


def pair(key, value, width):
    dots = width - len(key) - len(value) - 3
    if dots < 2:
        raise ValueError(f"Row too long by {2 - dots}: {key}: {value}")
    return span("key", key) + ":" + span("dots", f" {'.' * dots} ") + span("value", value)


def info_line(row):
    if len(row) == 1:
        return escape(row[0]) + span("dots", " " + "-" * (COLS - len(row[0]) - 1))
    if len(row) == 2:
        return pair(*row, COLS)
    left = (COLS - 3) // 2
    return pair(*row[:2], left) + span("dots", " | ") + pair(*row[2:], COLS - 3 - left)


def text(x, y, chars, size, advance, body):
    """textLength pins the width, so columns line up whichever monospace font the visitor has."""
    return f'<text x="{x}" y="{y:.1f}" font-size="{size}" textLength="{chars * advance:.1f}"{" font-weight='bold'" if size == ART_SIZE else ""}>{body}</text>'


def build(theme, s):
    c = THEMES[theme]
    art = (ROOT / f"assets/portrait-{theme}.txt").read_text().splitlines()
    inks = (ROOT / "assets/portrait-inks.txt").read_text().splitlines()
    info = rows(s)
    art_width = round(len(inks[0]) * ART_CHAR)
    info_x = PAD + art_width + GAP
    width = round(info_x + COLS * CHAR + PAD)
    height = round(max(len(art) * ART_LEADING, len(info) * LEADING) + 2 * PAD)
    art_y = (height - len(art) * ART_LEADING) / 2 + 5
    info_y = (height - len(info) * LEADING) / 2 + 15

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        "font-family=\"Consolas,Menlo,'DejaVu Sans Mono','Liberation Mono',monospace\">",
        f"<style>text{{fill:{c['text']};white-space:pre}}.key{{fill:{c['key']}}}"
        f".value{{fill:{c['value']}}}.dots{{fill:{c['dots']}}}"
        + "".join(f".{k}{{fill:{v}}}" for k, v in c["inks"].items()) + "</style>",
        f'<rect width="{width}" height="{height}" rx="15" fill="{c["bg"]}"/>',
    ]
    for i, (glyphs, tones) in enumerate(zip(art, inks, strict=True)):
        start = len(glyphs) - len(glyphs.lstrip())
        cells = list(zip(glyphs, tones))[start:]
        if cells:
            body = "".join(span(ink, "".join(g for g, _ in run)) for ink, run in groupby(cells, key=lambda x: x[1]))
            out.append(text(round(PAD + start * ART_CHAR, 1), art_y + i * ART_LEADING, len(cells), ART_SIZE, ART_CHAR, body))
    out += [text(info_x, info_y + i * LEADING, COLS, 15, CHAR, info_line(r)) for i, r in enumerate(info) if r]
    (ROOT / f"{theme}_mode.svg").write_text("\n".join(out) + "\n</svg>\n")


if __name__ == "__main__":
    numbers = stats()
    for name in THEMES:
        build(name, numbers)
    print("Built dark_mode.svg and light_mode.svg:", numbers)
