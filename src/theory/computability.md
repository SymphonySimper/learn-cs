# Turing machines and computability

In 1936, before there were computers, Alan Turing defined what computing is, and then proved that there are things no computer will ever do. These are not questions of speed. No machine, however fast and large, can do them, and some of them would be very practical.

## The machine

A **Turing machine** has

- a tape of cells, endless in length, each holding a symbol;
- a head that reads and writes one cell;
- a finite number of states;
- a table: in state q, reading symbol s → write a symbol, move left or right, go to another state.

```c
#include <stdio.h>
#include <string.h>

typedef struct { char write; int move; int next; } Rule;

int main(void) {
    /* Adds one to a binary number. States: 0 go right, 1 carry, 2 halt. */
    Rule table[2][3] = {
        /*          '0'            '1'            blank      */
        /* 0 */ {{'0', +1, 0}, {'1', +1, 0}, {'_', -1, 1}},
        /* 1 */ {{'1',  0, 2}, {'0', -1, 1}, {'1',  0, 2}},
    };
    char tape[] = "____1011____";
    int head = 4, state = 0, steps = 0;
    while (state != 2) {
        int s = tape[head] == '0' ? 0 : tape[head] == '1' ? 1 : 2;
        Rule r = table[state][s];
        tape[head] = r.write;
        head += r.move;
        state = r.next;
        steps++;
    }
    printf("%s after %d steps\n", tape, steps);
}
```

```output
____1100____ after 8 steps
```

It is absurdly primitive. And yet it can compute whatever your laptop can, only much more slowly.

## The Church–Turing thesis

At the same time, Alonzo Church had defined computing in a completely different way, with functions (the **lambda calculus**). The two turned out to be equally powerful. So did all later proposals: register machines, cellular automata, every programming language.

The **Church–Turing thesis**: whatever can be computed by any mechanical procedure can be computed by a Turing machine. It cannot be proved, because "mechanical procedure" is not a mathematical notion. But in ninety years nobody has found a counter-example. Quantum computers are none: they are faster at some things, but do not compute anything new.

A system is **Turing-complete** if it can simulate any Turing machine (ignoring that real memory is finite). It takes little: conditional branching and unlimited memory. Conway's Game of Life is, and so are spreadsheets, C++ templates, the card game Magic, and PowerPoint animations. Often it happens by accident, and is a warning sign: with that power, nobody can predict any more what an input will do.

## The universal machine

Turing also described *one* machine that reads the description of any other from its tape and imitates it. Program and data are the same kind of thing. That is the idea of the general-purpose computer, of the interpreter, and of the emulator.

## The halting problem

Here is a program that every developer would like to have: `halts(p, x)` says whether program p stops on input x, or runs for ever. Simply running p does not help: if it is still running after a year, you know nothing.

**It cannot exist.** Suppose that you had it. Then write:

```python,ignore
def paradox(p):
    if halts(p, p):
        while True: pass      # loop for ever
    else:
        return                # stop
```

Now ask: does `paradox(paradox)` stop?

- If yes, then `halts` says yes, so it loops for ever. Contradiction.
- If no, then `halts` says no, so it stops. Contradiction.

So `halts` was impossible. This is Cantor's diagonal argument from the chapter on sets, in code: `paradox` differs from *every* program p in what it does on input p.

(`halts` is still possible for *many* programs. It cannot be right for *all*.)

## Everything interesting is undecidable

A problem is **decidable** if some program answers it correctly for every input, and always stops. From the halting problem, one shows by **reduction** that others are undecidable as well: "if I could solve X, I could solve halting".

- Do two programs do the same?
- Is this line of code ever reached?
- Can this variable ever be null?
- Is this program a virus?
- Does this equation have a whole-number solution (Hilbert's tenth problem)?
- What is the shortest program that prints this string (Kolmogorov complexity)?

**Rice's theorem** sums it up: every non-trivial question about what a program *computes* is undecidable. (Questions about its text are fine: "does it contain a loop?")

## What this means for tools

A perfect bug finder is impossible. Every real tool gives up something:

| It gives up | It becomes | Example |
|---|---|---|
| finding everything | **unsound**, but useful | linters, many static analysers |
| accepting all good programs | **conservative** | type checkers, Rust's borrow checker |
| always ending | may run for ever or say "do not know" | theorem provers, SMT solvers |
| Turing-completeness | a restricted language | eBPF, SQL without recursion, configuration languages |

When the Rust compiler rejects a program that you know is right, this is not a lack of effort. It has to be on the safe side, because the exact answer does not exist in general. (It does get better at recognising more safe programs.)

A tool that reports no false alarms *and* misses nothing would contradict Turing.

## A program that prints itself

A **quine** is a program that prints its own source. It exists in every Turing-complete language (**Kleene's recursion theorem**). The trick is to use the same text twice, once as code and once as data:

```python
s = 's = %r\nprint(s %% s)'
print(s % s)
```

```output
s = 's = %r\nprint(s %% s)'
print(s % s)
```

Ken Thompson used the same idea in "Reflections on Trusting Trust" (1984). He described a compiler that inserts a back door whenever it compiles the login program, and inserts *this very trick* whenever it compiles itself. The source code is clean, and the back door persists. You cannot trust code only because you have read it.

## Gödel's theorem

A few years before Turing, Kurt Gödel showed that any consistent mathematical system that can handle arithmetic contains true statements that it cannot prove. It is a close relative. If every true statement had a proof, a program could decide halting: search in parallel for a proof that p stops and for a proof that it does not. One of them would be found.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Turing-complete | Able to compute whatever is computable |
| Decidable | Some program always gives the right answer |
| Semi-decidable, RE | A "yes" is always found, a "no" may take for ever |
| Halting problem | Does this program stop? Undecidable |
| Reduction | "If I could solve A, I could solve B" |
| Rice's theorem | Everything about behaviour is undecidable |
| Sound / complete (analysis) | Misses no real bug / reports no false one. Usage varies, so ask |
| Quine | A program that prints itself |
| Total language | One in which every program ends |

## Exercises

1. Is it decidable whether a program stops *within a million steps*?
2. Your computer has finite memory. So is halting decidable for it?
3. Show that "does program p ever print the word hello?" is undecidable.
4. A colleague wants to add loops and conditions to your configuration format. What do you answer?

<details><summary>Answers</summary>

1. Yes. Run it for that long and look.
2. In principle yes: there are finitely many states, so if one repeats, it loops. But with 16 GB there are more states than you can ever go through. Practically it changes nothing.
3. Given any program q, build p: "run q, without its output, then print hello". p prints hello exactly if q stops. So a solution would solve halting.
4. That you will lose the ability to analyse it: whether it ends, what it reads, whether two versions are equal. Either keep it weak, or use a real language from the beginning.

</details>

## Going deeper

- *The Annotated Turing*, Charles Petzold. Turing's paper, explained line by line.
- *Gödel, Escher, Bach*, Douglas Hofstadter.
- "Reflections on Trusting Trust", Ken Thompson. Three pages.
