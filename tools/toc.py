#!/usr/bin/env python3
"""Link the chapters that exist in src/SUMMARY.md, and unlink the ones that do not.

Each chapter line keeps its path in a comment, so a planned chapter knows where
its file goes: `- [Title](path) <!-- path -->`.
"""

import pathlib
import re

SRC = pathlib.Path(__file__).resolve().parent.parent / "src"


def main():
    summary = SRC / "SUMMARY.md"

    def link(m):
        return f"[{m[1]}]({m[2] if (SRC / m[2]).exists() else ''}) <!-- {m[2]} -->"

    text = re.sub(r"\[([^\]]+)\]\([^)]*\) <!-- (\S+) -->", link, summary.read_text())
    summary.write_text(text)
    done = len(re.findall(r"\]\([^)]+\)", text))
    print(f"{done} of {len(re.findall('<!--', text))} chapters written")


if __name__ == "__main__":
    main()
