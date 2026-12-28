# Interviews

An interview tests a game that only partly resembles the job. You can think that's wrong and still learn the game. It isn't talent, but a small number of patterns plus practice in thinking aloud. All the content is already in this book. This page shows how to find it under pressure.

## Coding: from signal to technique

| In the question | Think of | Chapter |
|---|---|---|
| "sorted", "find the smallest x for which …" | binary search | [sorting and searching](../algorithms/sorting.md) |
| "pair with sum …", "have I seen this before?" | hash table | [hash tables](../algorithms/hash-tables.md) |
| contiguous piece, "longest … without …" | two pointers, sliding window | [sequences](../algorithms/sequences.md) |
| "the k largest", "always the next" | heap | [heaps](../algorithms/heaps.md) |
| brackets, "the next larger one" | stack | [sequences](../algorithms/sequences.md) |
| fewest steps, all the same length | breadth-first search | [graphs](../algorithms/graphs.md) |
| "in which order", prerequisites | topological sorting | [graphs](../algorithms/graphs.md) |
| "how many ways", "minimum cost", choices that repeat | dynamic programming | [dynamic programming](../algorithms/dynamic-programming.md) |
| "all combinations" | backtracking | [recursion](../algorithms/recursion.md) |
| overlapping intervals | sort by start | [sorting](../algorithms/sorting.md) |

The size of the input betrays what's expected (about 10⁸ simple steps per second):

| n up to | feasible |
|---|---|
| 12 | n! |
| 25 | 2ⁿ |
| 500 | n³ |
| 5000 | n² |
| 1,000,000 | n log n, n |
| 10¹⁸ | log n |

## The order

1. **Ask.** Empty input? Negative numbers? Duplicates? How large can it get? Do an example by hand. (3 minutes)
2. **Say the simple solution**, with its cost. Even if it's slow, it's a base.
3. **Improve**: what is being calculated twice? What would be easy if it were sorted, or if I could look it up?
4. **Agree** before you write. "I'd do it like this: … Shall I?"
5. **Write**, with sensible names, and say what you're doing.
6. **Test it yourself**: step through a small example, then the edge cases. Finding your own bug makes a *good* impression.

Stuck? Say it aloud, with what you've tried. The other person mostly wants to help, and what's being tested is how it is to work with you.

The patterns with code, and a practice path from the very beginning, are in [their own chapter](../algorithms/practice.md).

Practising: 60–100 problems by *pattern*, not 500 at random. 30 minutes each, then read the solution, and do it again a week later without help. A few times with a real person.

## The other rounds

**System design**: [the method](../backend/method.md) and [case studies](../backend/case-studies.md). **Debugging or review**: increasingly common, and closer to the job. **Fundamentals**: "what happens when you enter an address in the browser?" is a walk through half this book ([DNS](../networks/dns.md), [TCP](../networks/tcp.md), [TLS](../networks/tls.md), [HTTP](../networks/http.md), [browser](../web/browser.md)). Go as deep as they let you.

**Behaviour**: "Tell me about a conflict / a mistake / something you're proud of." Prepare five true stories, each in two minutes:

- **Situation**: two sentences.
- **Task**: what was *your* part?
- **Action**: what did *you* do, and why that way? This is the longest part.
- **Result**: with a number if possible, and what you'd do differently today.

If they ask about a mistake, name a real one. "I'm too much of a perfectionist" is not an answer.

**Your questions** are part of it: "How does a change get into production here?" "What woke you up last?" "What happened to the last person who made a big mistake?" The answers tell you more than the website does.

## Afterwards

A refusal says little: good people fail often, since the method is noisy. Write down what you couldn't do, look at it the same evening, and carry on.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Whiteboard, live coding | Solving while others watch |
| Take-home | Task for at home |
| STAR | Situation, task, action, result |
| Brute force | The simple, slow way |
| Bar raiser, loop | Independent interviewer; all the rounds together |
| Levelling | Which grade you're hired at |

## Exercises

1. Take three problems you haven't seen. Name only the pattern and the cost, without writing code. Then check.
2. Write down your five stories, and tell one to somebody aloud.

<details><summary>Answers</summary>

1. If you're wrong, add the *signal* you overlooked to your own copy of the table.

</details>

## Going deeper

- *Cracking the Coding Interview*, Gayle Laakmann McDowell.
- neetcode.io: problems sorted by pattern.
- *Programming Pearls*, Jon Bentley: the same skill, but for pleasure.
