# learn-cs

A book that teaches all of computer science from zero, for one reader: a working engineer who wants solid fundamentals and then depth, whose maths is rusty, and who is weak at data structures and algorithms. It is built with mdBook and published to GitHub Pages.

## Writing

- Build up. A chapter may only rely on chapters before it, or must link ahead and say so. Define each technical word in bold the first time it is used, in plain words.
- Say why something exists (the problem it solves) before how it works. Then show a small concrete case with real numbers, then the general rule, then where it breaks.
- Plain, direct English. No hype, no filler, no "simply" or "just" for things that are not simple.
- Simple words and whole sentences, one idea in each. Not "whoever", "hence", "thus" or "upon", but "if you", "so", "that is why" and "on". Split a sentence of more than about 25 words. A row of fragments is also hard to read: write out what follows from what.
- Simple English does not mean less content. Keep the depth and the real terms, and make the steps smaller.
- Say when something is a simplification, and when practitioners disagree.
- Code is C in the early parts and Rust from the Rust part on, except where a field has its own language (SQL, JavaScript, GLSL, assembly, Python for machine learning).
- Each chapter ends with `## Jargon you can now read` (a table), `## Exercises` (with answers in `<details>`), and `## Going deeper` (a few sources that are truly worth it).
- Diagrams are plain text in `text` fences, so they need no tools.
- Inline maths is `\\( x \\)`, and display maths is `\\[ x \\]`. Inside them, write `\\_` or avoid pairs of underscores and asterisks that Markdown would take as emphasis.
- Chapters that are planned but not written have an empty link in `src/SUMMARY.md`. mdBook shows them greyed out.
- A new term also goes in the chapter's jargon table. `src/reference/glossary.md` is built from these tables by `just toc`: never edit it by hand.

## Step-by-step chapters

Where a topic is hard for a beginner, a slow chapter comes directly before the dense one: `sorting-by-hand.md` before `sorting.md`, and likewise for C, pointers, Rust, ownership, state machines, BFS/DFS, dynamic programming, trees, how a language works, GPUs and shaders. The dense chapter links to it in its first lines.

- Work one tiny example by hand, showing every state, before any code. Then the code prints the same steps.
- Assume nothing beyond the chapters before it. Explain one idea at a time, and name the usual mistakes.
- If the reader finds a topic too fast, add such a chapter rather than stretching the dense one.
- `algorithms/practice.md` is the practice path. Link new algorithm chapters there.

## Tutor skill

`.agents/skills/tutor/SKILL.md` tests the reader on a chapter, or explains what they did not understand. Use it when they ask for either. A passage that confused them is a passage to improve.

## Adding a chapter

1. Search `src/` for the topic first. Extend an existing chapter if a section is enough: the book should cover everything, without repeating itself or bloating.
2. Write `src/<part>/<name>.md`, and put `- [Title](<part>/<name>.md) <!-- <part>/<name>.md -->` at its place in `src/SUMMARY.md`. The path in the comment is required. `just toc` takes the title from the chapter's H1.
3. If the topic was mentioned briefly elsewhere, link from there, and keep the full explanation in one place.
4. Run `just check --fill`, read the filled outputs, and correct the text if they show something else than it claims.
5. Run `just toc`, then `just check` without arguments.

The checks prove that programs run and links resolve, not that the prose is true. Look up facts you are not sure of (versions, dates, limits, API details), and do not invent sources for "Going deeper".

## Code in the book

`tools/check.py` compiles and runs each complete program. If the next fence is `output`, what is printed must match exactly, so never write expected output by hand: put `?` in the block and run `just check --fill`. Programs whose output varies (timings, addresses) must use a `text,sample` fence. A `?` that is left over fails the check.

Fences that run: `c`, `rust`, `python` and `js`. C and Rust run if they have a `main`, Python and JavaScript only if an `output` block follows directly. Everything else (`bash`, `sql`, `glsl`, `kotlin`, ...) is only shown, so test it by hand where you can. CUDA code goes in a `text` fence. Programs use only the standard library, print the same on every run (fix the random seed) and finish within seconds. All rules are at the top of the script.

## Commands

`just serve`, `just build` and `just check [files]`. Run `just toc` after adding a chapter or changing a jargon table. Without mdBook on the PATH, `just` runs it through Nix.

CI (`.github/workflows/pages.yml`) runs the check on each push, fails if the glossary is out of date, then deploys `main` to https://symphonysimper.github.io/learn-cs/. A push to `main` is therefore public within minutes.

## Commits

Linux kernel style: `subsystem: summary`, in the imperative. Subsystems are the directories in `src/` (`maths`, `machine`, `networks`, ...) and `tools`. Use `repo` for setup and conventions, and `treewide` for changes across the whole tree.
