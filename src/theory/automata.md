# Automata and regular languages

If you never quite understood what a state machine is, begin with [step by step](by-hand.md).

What can a computer do *in principle*? To answer this, theory studies machines so simple that you can prove things about them. We begin with the weakest: machines with no memory except the state they are in. They turn out to be very useful.

## Languages

In this part, a **language** is a set of strings over some alphabet. "All binary numbers divisible by 3" is a language, and so is "all valid C programs". A yes/no problem is the question whether a string is in a language. So by studying which languages a machine can recognise, we study which problems it can solve.

## Finite automata

A **deterministic finite automaton** (DFA) has a finite number of states, a start state, some accepting states, and for each state and symbol exactly one next state. Read the input once, symbol by symbol. If you end in an accepting state, the answer is yes.

Binary numbers divisible by 3: the state is the remainder so far. Reading a digit d turns the value v into 2v + d.

```text
state   0    1
> 0     0    1       > start and accept
  1     2    0
  2     1    2
```

```c
#include <stdio.h>

int divisible_by_3(const char *bits) {
    static const int next[3][2] = {{0, 1}, {2, 0}, {1, 2}};
    int state = 0;
    for (; *bits; bits++) state = next[state][*bits - '0'];
    return state == 0;
}

int main(void) {
    printf("%d %d %d\n", divisible_by_3("110"), divisible_by_3("111"),
           divisible_by_3("1111011"));
}
```

```output
1 0 1
```

It never stores the number, which may have a million digits. Three states are its entire memory.

A **nondeterministic** automaton (NFA) may have several next states for a symbol, or move without reading anything. It accepts if *some* sequence of choices leads to an accepting state. That seems more powerful and is not: keep track of the *set* of states in which it could be. That set is itself one of finitely many, so it can be a state of a DFA (**subset construction**). An NFA with n states may need up to \\( 2^n \\) states as a DFA, but usually far fewer.

## Regular expressions

A **regular expression** in the theoretical sense is built from:

- single symbols, `a`;
- one after another, as in `ab`;
- either, `a|b`;
- repetition, zero or more times, as in `a*`.

All else (`+`, `?`, `[a-z]`, `{3}`) is shorthand.

**Kleene's theorem**: regular expressions, NFAs and DFAs describe exactly the same languages, the **regular languages**. The proof is a construction, and it is what a regex engine does: expression → NFA → (perhaps lazily) DFA.

Matching by simulating the NFA takes O(n · m), without any backtracking. Here is a tiny version for expressions with `.`, `*` and literals, which keeps a set of positions in the pattern as bits:

```c
#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* A set bit i means: we could be at position i of the pattern. */
static uint64_t skip_stars(const char *p, uint64_t s) {
    for (size_t i = 0; p[i]; i++)
        if (s >> i & 1 && p[i + 1] == '*') s |= 1ull << (i + 2);
    return s;
}

int match(const char *p, const char *text) {
    uint64_t s = skip_stars(p, 1);
    for (; *text; text++) {
        uint64_t next = 0;
        for (size_t i = 0; p[i]; i++)
            if (s >> i & 1 && (p[i] == '.' || p[i] == *text))
                next |= 1ull << (p[i + 1] == '*' ? i : i + 1);
        s = skip_stars(p, next);
    }
    return s >> strlen(p) & 1;
}

int main(void) {
    printf("%d %d %d\n", match("a*b", "aaab"), match("a.c", "abd"), match(".*x.*", "wxyz"));
    printf("%d\n", match("a*a*a*a*a*a*a*a*b", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"));
}
```

```output
1 0 1
0
```

The last one would make a backtracking engine work for a very long time. Here it is instant.

## What they cannot do

No DFA recognises "some number of a's followed by the *same* number of b's". Proof: the machine has k states, say. While reading k + 1 a's, it is in some state twice (pigeonhole), after i and after j of them. From there on, it cannot tell the two apart, so it treats \\( a^i b^i \\) and \\( a^j b^i \\) alike. One of the answers is wrong.

**Finite memory cannot count without limit.** (The formal version of this argument is the **pumping lemma**.)

So nested brackets are not regular, and neither is HTML. That is the serious core of the famous Stack Overflow answer about parsing HTML with regular expressions. Regexes with backreferences are more than regular, and matching them is NP-hard.

## Good properties

Regular languages are as well-behaved as anything in computing:

- Union, intersection and complement of regular languages are regular.
- Each has one smallest DFA, which can be computed. So you can *decide* whether two expressions mean the same. For more powerful machines, this becomes impossible.

## Where you meet them

- The first step of every compiler, which splits text into words (lexer).
- `grep`, and other tools for search and validation.
- Protocols: TCP is specified as a state machine.
- User interfaces, game characters, order processing. If your code has several boolean flags that must agree, draw the automaton.
- Hardware controllers.
- **Model checking**: a tool explores all states of a protocol and checks that the bad ones cannot be reached.

## Jargon you can now read

| Term | Meaning |
|---|---|
| DFA, NFA | Deterministic, nondeterministic finite automaton |
| Regular language | What such machines can recognise |
| Kleene star | Zero or more repetitions |
| Nondeterminism | Several possible next steps; accepts if one works |
| Pumping lemma | A tool to prove that something is not regular |
| State machine | An automaton in practice |
| Alphabet, symbol | The set of characters; one of them |

## Exercises

1. Draw a DFA for all strings over a and b in which `ab` never occurs.
2. Is "an even number of zeros and an odd number of ones" regular? How many states?
3. Is "all valid dates in the form DD/MM/YYYY, leap years included" regular?
4. Write a regular expression for numbers such as `-3`, `0.5`, `12.25`, but not `.5` or `007`.

<details><summary>Answers</summary>

1. After the first a, no b may follow, so the strings are b…ba…a. States: "only b so far", "seen an a", "dead".
2. Yes. Four states, one per combination of two parities.
3. Yes, since the set is finite. Every finite set is regular. (Whether a regex is the *right tool* is another matter.)
4. `-?(0|[1-9][0-9]*)(\.[0-9]+)?`

</details>

## Going deeper

- *Introduction to the Theory of Computation*, Michael Sipser. The textbook for this whole part, and a very good one.
- "Implementing Regular Expressions", Russ Cox (website).
