# How to use this book

## Read in order, at first

The first four parts (maths, the machine, C, operating systems) hold up everything else. Read them in order. If a maths chapter feels slow, read as far as you can follow, go on, and come back when a later chapter needs it. The maths part is there to be used, not finished.

After that, the parts depend on each other loosely:

| To read | You need first |
|---|---|
| Data structures and algorithms | Maths up to counting, C |
| Theory of computation | Logic, sets |
| Programming languages and compilers | C, data structures, some theory |
| Rust | C |
| Networks | Operating systems |
| Security | Number theory, C, networks |
| Databases | Operating systems, data structures |
| Distributed systems | Networks, databases |
| System design | Networks, databases, distributed systems |
| Web front end | Networks |
| Graphics | Trigonometry, vectors and matrices |
| Physics | Derivatives and integrals, vectors |
| Games | Graphics, physics |
| Machine learning | Linear algebra, derivatives, probability |
| Large language models | Machine learning |

## Type the code

Do not copy and paste. Typing makes you notice things that reading skips over. Then break the program on purpose: change a number, remove a line, and predict what will happen before you run it. A wrong prediction is the most useful thing in this book, because it shows you exactly where your model is off.

You need a Unix-like system (Linux, macOS, or WSL on Windows), a C compiler and, later, Rust:

```bash
gcc -std=gnu17 -Wall -Wextra -g program.c -o program -lm && ./program
```

```bash
rustc --edition=2021 program.rs && ./program
```

## Do the exercises

Each chapter ends with a few. Answers are hidden under them. Try for at least ten minutes before you look. Being stuck is where the learning happens. Reading an answer you did not struggle for feels like learning, and mostly is not.

## Test yourself later

Memory fades unless you pull on it. A routine that works:

1. When you finish a chapter, close it and write down its main ideas from memory. Then check what you missed.
2. A day later, a week later and a month later, look only at the "Jargon you can now read" table of that chapter. Cover the right column and explain each word aloud.
3. When you cannot explain one, reread only that section.

## Build things

Reading gives you recognition. Building gives you ability. Aim for one project per part, and prefer finishing small ones over starting big ones. Good first projects by part: a memory allocator, a shell, a hash table, a small interpreter, an HTTP server, a key-value store, a replicated log, a software renderer, a physics engine, a tiny language model.

## Let an agent test you

The [book's repository](https://github.com/SymphonySimper/learn-cs) contains a **tutor** skill for coding agents such as Claude Code. Open the agent in the repository's folder and write:

```text
/tutor test pointers              it asks one question at a time, and says what was right or wrong
/tutor explain "p + 1 means one item further"      paste any sentence, link or word that confuses you
```

Answer from memory, without looking at the chapter. An agent can be wrong too. If its answer and the book disagree, run the code or look at a source.

## Use forums as a test

Once a week, open a technical discussion that would have lost you before. Write down each word you do not know and look it up. Notice how the list shrinks.

## How long it takes

At an hour a day, expect many months. There is no prize for speed. Someone who has worked through half of this carefully is ahead of someone who has skimmed all of it.
