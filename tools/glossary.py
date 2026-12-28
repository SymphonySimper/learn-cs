#!/usr/bin/env python3
"""Build src/reference/glossary.md from the "Jargon you can now read" table of each chapter.

Never edit the glossary by hand: edit the chapter's table and run `just toc`.
With --check, only report whether the glossary is up to date.
"""

import pathlib
import re
import sys

SRC = pathlib.Path(__file__).resolve().parent.parent / "src"
OUT = SRC / "reference/glossary.md"
HEAD = """# Glossary

Every term from the "Jargon you can now read" tables, in alphabetical order, with the chapter that explains it. If a row names several terms, their meanings are separated by semicolons in the same order. The search (press `s`) also finds terms in the middle of a chapter.
"""


def parts(terms):
    """Split at commas, but not inside brackets, code or maths."""
    masked = re.sub(r"`[^`]*`|\([^)]*\)|\\\\\(.*?\\\\\)", lambda m: "_" * len(m[0]), terms)
    cuts = [m.start() for m in re.finditer(r", ", masked)]
    return [terms[a:b].strip(", ") for a, b in zip([0, *cuts], [*cuts, len(terms)])]


def key(term):
    """Letters and digits first, so that `-i` or "quotes" do not decide the order."""
    return re.sub(r"[^a-z0-9]+", " ", term.lower()).strip() or term.lower()


def build():
    entries = []
    for title, path in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", (SRC / "SUMMARY.md").read_text()):
        if path == "reference/glossary.md":
            continue
        text = (SRC / path).read_text()
        table = re.search(r"^## Jargon you can now read\n\n\|.*\n\|[-|]+\n((?:\|.*\n)+)", text, re.M)
        if not table:
            continue
        for row in table[1].splitlines():
            cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", row)[1:-1]]
            if len(cells) != 2:
                sys.exit(f"{path}: expected two cells: {row}")
            terms, meaning = cells
            first, *others = parts(terms)
            entries.append((key(first), f"- **{terms}**: {meaning} ([{title}](../{path}))"))
            entries += [(key(o), f"- **{o}**: see *{first}*") for o in others if key(o)[:4] != key(first)[:4]]

    lines, letter = [HEAD], None
    def section(k):
        return k[0].upper() if k[0].isascii() and k[0].isalpha() else "0-9 and signs"

    for k, line in sorted(set(entries), key=lambda e: (section(e[0]), e)):
        now = section(k)
        if now != letter:
            letter = now
            lines.append(f"\n## {letter}\n")
        lines.append(line)
    return "\n".join(lines) + "\n", len(entries)


def main():
    text, count = build()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text() != text:
            sys.exit("the glossary is out of date: run `just toc`")
        return
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(text)
    print(f"glossary: {count} entries")


if __name__ == "__main__":
    main()
