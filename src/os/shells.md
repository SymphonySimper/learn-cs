# Shells, terminals and signals

You use them every day. Few people can say what happens between a key press in a terminal and the output of a program. The words terminal, shell, console and command line are mixed up constantly, so let us separate them.

## Who is who

- A **terminal** was once a device: a screen and a keyboard on a cable. Today it is a program that imitates one, a **terminal emulator**: Alacritty, iTerm, Windows Terminal. It draws characters and sends key presses. It knows nothing about commands.
- A **shell** is a program that reads commands and starts other programs: bash, zsh, fish. It draws nothing.
- Between the two, the kernel has a **pseudo-terminal** (PTY), a two-way pipe with special features.

```text
 keyboard -> terminal emulator -> [ PTY in the kernel ] -> shell or program
 screen   <- terminal emulator <- [                   ] <-
```

The PTY has a **line discipline**. In its normal (**cooked**) mode, it shows what you type, handles Backspace, and hands over a line only when you press Enter. It also turns Ctrl+C into the signal `SIGINT`. In **raw mode**, each key goes to the program at once. Editors such as vim, and shells with fancy editing, use it. If a program crashes in raw mode, the terminal seems broken. `reset` repairs it.

Colours and cursor movements are **escape sequences** in the output: `ESC [ 31 m` means "red from here on".

```c
#include <stdio.h>
#include <unistd.h>

int main(void) {
    if (isatty(1)) printf("\x1b[31mred\x1b[0m\n");
    else printf("not a terminal, so no colours\n");
}
```

```output
not a terminal, so no colours
```

Well-behaved programs check with `isatty`, as here. That is why `ls` prints columns on the screen but one name per line into a pipe.

## What a shell does with a line

`grep -i "$name" *.txt | sort > out.txt`

1. **Split** into words, minding quotes.
2. **Expand**: variables (`$name`), commands (`$(date)`), patterns (`*.txt` becomes a list of files, which is **globbing**).
3. **Build** the pipeline and the redirections.
4. **Find** each program in the directories listed in `PATH`.
5. **Fork and exec** each one.
6. **Wait**, and store the exit code of the last in `$?`.

The program never sees the star. It receives finished file names.

This order explains the most common bug in scripts: after `$name` is expanded, the result is split *again* at spaces. If a file is called `my file.txt`, then `rm $f` deletes `my` and `file.txt`. **Always write `"$f"` in quotes.** Single quotes stop all expansion.

## Redirection

| Syntax | Effect |
|---|---|
| `> f`, `>> f` | stdout to a file; append |
| `2> f` | stderr to a file |
| `> f 2>&1` | both. The order matters: "2 goes where 1 goes *now*" |
| `< f` | stdin from a file |
| `a \| b` | stdout of a to stdin of b |
| `a && b`, `a \|\| b` | b only if a succeeded; only if it failed |
| `<(cmd)` | the output of a command as if it were a file |
| `$(cmd)` | the output of a command as text |

Data goes to stdout, and messages go to stderr. So messages still appear when the data goes into a file.

## Environment

Each process has **environment variables**, a list of `NAME=value`. Children get a *copy*. So a script cannot change the variables of the shell that started it, unless you `source` it, which runs it in the same shell. `export` marks variables that children should inherit.

`PATH` decides which program runs. "Command not found", though it is installed, means that its directory is not in `PATH`.

## Scripts

A first line such as `#!/usr/bin/env bash` (the **shebang**) tells the kernel which interpreter to start. Begin scripts with:

```bash
set -euo pipefail
```

Stop at errors, treat unset variables as errors, and let a pipeline fail if any part fails. It has odd corner cases, but it is far better than the default, which carries on after errors. The tool **ShellCheck** finds most mistakes. When a script needs data structures or passes a hundred lines, use a real language.

## Jobs

Ctrl+Z pauses the foreground program, `bg` lets it go on in the background, `fg` brings it back. A pipeline forms a **process group**, so Ctrl+C reaches all of its parts.

When you close the terminal, the kernel sends `SIGHUP` to its programs, and most die. `nohup` ignores the signal. **tmux** solves it better: it owns the PTY itself, so your programs survive when you disconnect.

**SSH** is the same picture with a network in between: your terminal talks to a PTY on another computer.

## The Unix philosophy

Small programs that do one thing, connected by streams of text. A classic that finds the ten most frequent words in a file:

```bash
tr -cs 'A-Za-z' '\n' < book.txt | tr 'A-Z' 'a-z' | sort | uniq -c | sort -rn | head
```

Its weakness is that text has no types. Each program parses again what the last one printed. `jq` for JSON, PowerShell and Nushell pass structured data instead.

Worth knowing well: `grep` (or `rg`), `find` (or `fd`), `sort`, `uniq`, `cut`, `awk`, `sed`, `xargs`, `jq`, `less`, `curl`.

## Jargon you can now read

| Term | Meaning |
|---|---|
| TTY, PTY | A terminal; a simulated one |
| Terminal emulator | The program that draws the window |
| Cooked, raw mode | Line by line, or key by key |
| ANSI escape codes | Character sequences for colour and cursor |
| Globbing | Expanding `*` and `?` into file names |
| Shebang | `#!` and the interpreter |
| Subshell | A copied shell, as in `( … )`, that cannot affect the original |
| dotfiles | Configuration files whose names start with a dot |
| POSIX sh | The common core of shell languages |

## Exercises

1. Why does `sudo echo x > /etc/file` fail with "permission denied"?
2. What is the difference between `cmd > f 2>&1` and `cmd 2>&1 > f`?
3. `find . -name *.c` works at times and fails at others. Why?
4. Write the word count pipeline above, and explain each step.

<details><summary>Answers</summary>

1. The redirection is done by your shell, without root rights, before `sudo` starts. Use `echo x | sudo tee /etc/file`.
2. In the second, stderr goes to where stdout was at that moment, the terminal, and only then does stdout go to the file.
3. The shell expands `*.c` if there are matches in the present directory. Write `'*.c'`, so that `find` gets the pattern.
4. Everything that is not a letter becomes a newline; make lower case; sort, so that equal words are neighbours; count neighbours; sort by number, descending; first ten.

</details>

## Going deeper

- "The TTY demystified", Linus Åkesson (website).
- *The Unix Programming Environment*, Kernighan and Pike.
- "The Art of Command Line" (on GitHub).
- Build your own shell. It joins all the chapters of this part.
