# learn-cs

A book that teaches all of computer science from zero, for one reader: a working engineer who wants solid fundamentals and then depth, and whose maths is rusty. It is built with mdBook and published to GitHub Pages.

## Writing

- Build up. A chapter may only rely on chapters before it, or must link ahead and say so. Define each technical word in bold the first time it is used, in plain words.
- Say why something exists (the problem it solves) before how it works. Then show a small concrete case with real numbers, then the general rule, then where it breaks.
- Plain, direct English. No hype, no filler, no "simply" or "just" for things that are not simple.
- Say when something is a simplification, and when practitioners disagree.
- Code is C in the early parts and Rust from the Rust part on, except where a field has its own language (SQL, JavaScript, GLSL, assembly, Python for machine learning).
- Each chapter ends with `## Jargon you can now read` (a table), `## Exercises` (with answers in `<details>`), and `## Going deeper` (a few sources that are truly worth it).
- Diagrams are plain text in `text` fences, so they need no tools.
- Inline maths is `\\( x \\)`, and display maths is `\\[ x \\]`. Inside them, write `\\_` or avoid pairs of underscores and asterisks that Markdown would take as emphasis.
- Chapters that are planned but not written have an empty link in `src/SUMMARY.md`. mdBook shows them greyed out.
- A new term also goes in the chapter's jargon table. `src/reference/glossary.md` is built from these tables by `just toc`: never edit it by hand.

## Code in the book

`tools/check.py` compiles and runs each complete program. If the next fence is `output`, what is printed must match exactly, so never write expected output by hand: put `?` in the block and run `just check --fill`. Programs whose output varies (timings, addresses) must use a `text,sample` fence. The rules are at the top of the script.

## Commands

`just serve`, `just build` and `just check [files]`. Run `just toc` after adding a chapter or changing a jargon table. CI runs the check on each push, then deploys `main`.

## Commits

Linux kernel style: `subsystem: summary`, in the imperative. Subsystems are the directories in `src/` (`maths`, `machine`, `networks`, ...) and `tools`. Use `repo` for setup and conventions, and `treewide` for changes across the whole tree.
