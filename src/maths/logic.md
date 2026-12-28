# Logic and proof

Tests show that your code works for the cases you tried. A proof shows that it works for all of them. You will rarely write formal proofs as an engineer, but you reason with the same tools whenever you ask "can this ever be null here?" or "why must this loop end?" Also, papers and algorithm books are written in this language.

## Propositions

A **proposition** is a statement that is either true or false. You combine them with operators you already know from code:

| Symbol | Name | In C | True when |
|---|---|---|---|
| \\( \lnot p \\) | not | `!p` | p is false |
| \\( p \land q \\) | and | `p && q` | both are true |
| \\( p \lor q \\) | or | `p \|\| q` | at least one is true |
| \\( p \oplus q \\) | xor | `p != q` | exactly one is true |
| \\( p \Rightarrow q \\) | implies | `!p \|\| q` | p is false, or q is true |
| \\( p \Leftrightarrow q \\) | if and only if ("iff") | `p == q` | both are the same |

**Implication** confuses everyone at first. "If it rains, I carry an umbrella" is broken only on a day when it rains and I have no umbrella. On dry days the promise is kept whatever I do. So when p is false, \\( p \Rightarrow q \\) is true. Code does this too: "every admin in this empty list is active" is true, and `all([])` returns true. This is called **vacuous truth**.

From \\( p \Rightarrow q \\) you can build two others:

- The **contrapositive**, \\( \lnot q \Rightarrow \lnot p \\), means exactly the same. No umbrella, so it is not raining.
- The **converse**, \\( q \Rightarrow p \\), does not. An umbrella does not prove rain.

Confusing the two is a common debugging error. "If the cache is stale, we see old data" does not let you conclude from old data that the cache is stale.

**De Morgan's laws** tell you how to push a "not" inside:

\\[ \lnot(p \land q) = \lnot p \lor \lnot q \qquad \lnot(p \lor q) = \lnot p \land \lnot q \\]

Use them to untangle conditions: `!(a && !b)` is `!a || b`.

## Quantifiers

- \\( \forall x \\), "for all x": like `all(...)`.
- \\( \exists x \\), "there exists an x": like `any(...)`.

Order matters. \\( \forall x \exists y \\) with "y is the mother of x" says that everyone has a mother. \\( \exists y \forall x \\) says that one person is the mother of everybody.

Negation flips the quantifier: "not all tests pass" is "there is a test that fails". So to disprove a "for all" you need only one **counterexample**, and to prove it no number of examples is enough.

## How to prove things

**Directly.** Start from what is given and take small steps. *The sum of two even numbers is even:* let them be \\( 2a \\) and \\( 2b \\). The sum is \\( 2(a+b) \\), which is even.

**By contradiction.** Assume the opposite and show that it leads to something impossible.

*There is no largest prime.* Suppose there were finitely many primes. Multiply them all together and add 1. The result leaves remainder 1 when divided by any of them, so none divides it. But each number above 1 has some prime divisor, so there is a prime missing from the list. Contradiction.

**By cases.** Split into situations that cover everything, and handle each one. This is what an exhaustive `match` does, and why compilers complain when you forget a case.

**By induction.** This is the important one for programmers, because it is how you reason about loops, recursion and data structures.

## Induction

To prove a statement for all natural numbers:

1. **Base case.** Show it for 0 (or 1).
2. **Inductive step.** Assume that it holds for some n (the **inductive hypothesis**) and show that then it holds for n + 1.

Like dominoes: the first falls, and each one knocks over the next.

*Claim:* \\( 1 + 2 + \dots + n = n(n+1)/2 \\).

- Base: for n = 1, the left is 1 and the right is 1 · 2 / 2 = 1.
- Step: assume it for n. Add n + 1 to both sides:

\\[ \frac{n(n+1)}{2} + (n+1) = \frac{(n+1)(n+2)}{2} \\]

which is the formula for n + 1. Done.

Recursion is induction run backwards. The base case is the base case. When you write a recursive call and *trust* that it works for the smaller input, you are using the inductive hypothesis. This is the practical trick for writing recursive code: do not trace it in your head. Check the base case, assume that the smaller call is right, and check that you combine the results correctly.

**Strong induction** lets you assume the claim for *all* smaller values, and **structural induction** works on trees: prove it for a leaf, then for a node, assuming its children.

## Loop invariants

An **invariant** is something that stays true while other things change. For a loop, find a statement that is

1. true before the loop starts,
2. kept true by each round,
3. and, together with the exit condition, gives you the result.

Binary search is famously easy to get wrong. Here the invariant does the thinking:

```c
#include <stdio.h>

/* Returns the index of the first element >= x, or n if there is none. */
int lower_bound(const int *a, int n, int x) {
    int lo = 0, hi = n;
    /* Invariant: everything before lo is < x,
       and everything from hi on is >= x. */
    while (lo < hi) {
        int mid = lo + (hi - lo) / 2;
        if (a[mid] < x)
            lo = mid + 1;   /* a[mid] and all before it are < x  */
        else
            hi = mid;       /* a[mid] and all after it are >= x  */
    }
    /* lo == hi, so the two regions meet here. */
    return lo;
}

int main(void) {
    int a[] = {2, 3, 3, 7, 11};
    printf("%d %d %d %d\n", lower_bound(a, 5, 3), lower_bound(a, 5, 4),
           lower_bound(a, 5, 0), lower_bound(a, 5, 99));
}
```

```output
1 3 0 5
```

Is `hi = mid` or `hi = mid - 1` right? Do not guess. Ask which one keeps the invariant. Does the loop end? \\( hi - lo \\) is a natural number that shrinks in each round, and such a sequence cannot go on forever. That quantity is called a **variant**, or termination measure.

Invariants are not only for loops. "The list is always sorted", "the balance equals the sum of the transactions" and "every pointer in this tree is valid" are invariants of data structures. Much of good design is choosing invariants and making it hard to break them.

## Safety and liveness

Two words from discussions of concurrent systems:

- A **safety** property says that something bad never happens. ("Two threads are never in the critical section together.") It is an invariant.
- A **liveness** property says that something good eventually happens. ("Every request is answered at some point.") It needs a termination argument.

A program that does nothing is perfectly safe. A program that answers at random is live. The hard part is having both.

## Jargon you can now read

| Term | Meaning |
|---|---|
| iff | If and only if |
| Vacuously true | True because there are no cases to check |
| Contrapositive | "If not q then not p", the same as "if p then q" |
| Counterexample | One case that disproves a general claim |
| Invariant | Something that stays true throughout |
| Without loss of generality (WLOG) | The other cases work the same way, so we treat one |
| Lemma, theorem, corollary | A helper result, a main result, an easy consequence |
| Necessary / sufficient | q is necessary for p, and p is sufficient for q, when p ⇒ q |
| QED or ∎ | End of proof |

## Exercises

1. Rewrite `!(x < 0 || x >= n)` without the leading `!`.
2. "If the build is green, the code was reviewed." The code was reviewed. Is the build green?
3. Prove by induction that a set of n elements has \\( 2^n \\) subsets.
4. State an invariant for a loop that finds the largest item of an array.
5. A colleague says: "It has never crashed in a year, so it cannot crash." Which quantifier did they get wrong?

<details><summary>Answers</summary>

1. `x >= 0 && x < n`, by De Morgan.
2. You cannot tell. That would be the converse.
3. Base: the empty set has one subset, itself, and \\( 2^0 = 1 \\). Step: take a set of n + 1 elements and pick one, called a. The subsets without a are the \\( 2^n \\) subsets of the rest. Those with a are the same ones with a added. Total: \\( 2 \cdot 2^n = 2^{n+1} \\).
4. After i rounds, `best` is the largest of the first i items.
5. "There exist many runs without a crash" is not "for all runs, no crash".

</details>

## Going deeper

- *How to Prove It*, Daniel Velleman. The standard gentle introduction.
- *Book of Proof*, Richard Hammack. Free online.
- *Programming in the 1990s*, Edward Cohen, or anything by Dijkstra on deriving programs from invariants.
