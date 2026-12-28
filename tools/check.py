#!/usr/bin/env python3
"""Check the book: programs compile and print what the text says, links resolve.

A fenced `c`, `rust`, `python` or `js` block is a complete program when it has a
main function (C, Rust) or is directly followed by an `output` block (Python,
JS). Complete programs are run. If the next fence is `output`, what the program
printed must match it. Add `,no_run` to a fence to only compile it, and
`,ignore` to skip it.

With --fill, an `output` block that holds only `?` is replaced by what the
program printed. Read the result: it shows what is true, not what was meant.
A `text,sample` block works the same, but is never compared. It is for output
that differs between runs or machines.
"""

import concurrent.futures
import os
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
FENCE = re.compile(r"^```([^\n`]*)\n(.*?)^```[ \t]*$", re.M | re.S)
LINK = re.compile(r"\[[^\]\n]*\]\(([^)\s]+)\)")
C_FLAGS = ["-std=gnu17", "-O1", "-Wall", "-Wextra", "-Werror=implicit",
           "-Wno-unused-parameter", "-pthread"]


FILL = "--fill" in sys.argv
filled = []


def fill():
    pages = {}
    for where, out in filled:
        name, line = where.rsplit(":", 1)
        pages.setdefault(name, []).append((int(line), out))
    for name, outs in pages.items():
        lines = (ROOT / name).read_text().split("\n")
        for line, out in sorted(outs, reverse=True):
            at = next(i for i in range(line, len(lines))
                      if lines[i] in ("```output", "```text,sample"))
            lines[at + 1:lines.index("```", at)] = out.split("\n")
            print(f"--- {name}:{line}\n{out}")
        (ROOT / name).write_text("\n".join(lines))


def run(cmd, cwd):
    env = dict(os.environ, LC_ALL="C")
    return subprocess.run(cmd, cwd=cwd, env=env, text=True, timeout=60,
                          errors="replace", stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def program(job):
    where, lang, attrs, code, expected = job
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        exe = tmp / "prog"
        if lang == "c":
            (tmp / "prog.c").write_text(code)
            build = ["gcc", *C_FLAGS, "prog.c", "-o", "prog", "-lm"]
        elif lang == "rust":
            code = re.sub(r"^# ?(?!\[|!)", "", code, flags=re.M)
            (tmp / "prog.rs").write_text(code)
            build = ["rustc", "--edition=2021", "-O", "-Adead_code", "prog.rs",
                     "-o", "prog"]
        else:
            build = None
            exe = tmp / ("prog.py" if lang == "python" else "prog.js")
            exe.write_text(code)
        try:
            if build:
                built = run(build, tmp)
                if built.returncode or "warning:" in built.stderr:
                    return f"{where}: does not compile cleanly\n{built.stderr}"
            if "no_run" in attrs:
                return None
            cmd = {"python": ["python3", "-I", str(exe)],
                   "js": ["node", str(exe)]}.get(lang, [str(exe)])
            ran = run(cmd, tmp)
        except subprocess.TimeoutExpired:
            return f"{where}: timed out"
        if ran.returncode:
            return f"{where}: exit status {ran.returncode}\n{ran.stdout}{ran.stderr}"
        if expected is not None:
            def clean(s):
                return "\n".join(l.rstrip() for l in s.strip().splitlines())
            if FILL and expected.strip() == "?":
                filled.append((where, ran.stdout.rstrip()))
            elif clean(ran.stdout) != clean(expected):
                return f"{where}: output differs\n--- book\n{expected}--- real\n{ran.stdout}"
    return None


def jobs(path, text):
    fences = list(FENCE.finditer(text))
    for i, m in enumerate(fences):
        lang, *attrs = [p.strip() for p in m[1].split(",")]
        lang = {"javascript": "js", "py": "python", "rs": "rust"}.get(lang, lang)
        if lang not in ("c", "rust", "python", "js") or "ignore" in attrs:
            continue
        expected = None
        if i + 1 < len(fences):
            kind, body = fences[i + 1][1].strip(), fences[i + 1][2]
            if kind == "output" or (kind == "text,sample" and body.strip() == "?"):
                expected = body
        has_main = {"c": r"\bint main\(", "rust": r"^\s*(async )?fn main\("}.get(lang)
        if has_main and not re.search(has_main, m[2], re.M):
            continue
        sample = i + 1 < len(fences) and fences[i + 1][1].strip() == "text,sample"
        if not has_main and expected is None and not sample:
            continue
        line = text.count("\n", 0, m.start()) + 1
        yield f"{path.relative_to(ROOT)}:{line}", lang, attrs, m[2], expected


def links(path, text):
    prose = FENCE.sub("", text)
    prose = re.sub(r"`[^`\n]*`", "", prose)
    if len(re.findall(r"^```", text, re.M)) % 2:
        yield f"{path.relative_to(ROOT)}: a code fence is not closed"
    for body in re.findall(r"^```(?:output|text,sample)\n\?\n```", "" if FILL else text, re.M):
        yield f"{path.relative_to(ROOT)}: an output block still holds only `?`"
    if prose.count("\\\\(") != prose.count("\\\\)") or \
       prose.count("\\\\[") != prose.count("\\\\]"):
        yield f"{path.relative_to(ROOT)}: maths delimiters are unbalanced"
    for maths in re.findall(r"\\\\\((.*?)\\\\\)|\\\\\[(.*?)\\\\\]", prose, re.S):
        maths = "".join(maths)
        if re.search(r"\*|(?<![\w\\])_|(?<!\\)\\(?![\w\s\\_])", maths):
            yield (f"{path.relative_to(ROOT)}: Markdown will change this maths, "
                   f"escape it: {maths.strip()}")
    for target in LINK.findall(prose):
        if re.match(r"[a-z]+:", target) or target.startswith("#"):
            continue
        if not (path.parent / target.split("#")[0]).exists():
            yield f"{path.relative_to(ROOT)}: broken link {target}"


def main():
    pages = [pathlib.Path(a).resolve() for a in sys.argv[1:] if a != "--fill"] or sorted(SRC.rglob("*.md"))
    problems, work = [], []
    summary = (SRC / "SUMMARY.md").read_text()
    for page in pages:
        text = page.read_text()
        problems += links(page, text)
        work += jobs(page, text)
        name = str(page.relative_to(SRC))
        if name != "SUMMARY.md" and f"({name})" not in summary:
            problems.append(f"src/{name}: not in SUMMARY.md")
    with concurrent.futures.ThreadPoolExecutor(1 if FILL else os.cpu_count()) as pool:
        problems += [p for p in pool.map(program, work) if p]
    fill()
    print("\n\n".join(problems))
    print(f"{len(pages)} pages, {len(work)} programs, {len(problems)} problems")
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
