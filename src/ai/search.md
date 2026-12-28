# Search and constraint solving

Before learning became fashionable, "artificial intelligence" mainly meant one thing: *searching cleverly*. That's not outdated. Timetables, chess programs, route planners, logistics and package managers work this way, with solutions that can be proven correct. And the strongest systems join both: search and learning.

## Problems as search

State, possible actions, goal, cost. That's a graph which you don't store but generate as you go. BFS, DFS, Dijkstra and A* you know already. What's new is what you do when the space is gigantic.

A good **heuristic** often comes from a *simplified problem*: leave out a rule. For the sliding puzzle: if tiles could move through one another, each would need its distance. That never overestimates, so A* finds the optimum.

**Iterative deepening**: depth-first with limit 1, then 2, 3 … It sounds wasteful, but the last level is larger than all the earlier ones together. It needs next to no memory.

## Constraints

Many problems aren't paths but **assignments**: variables, domains, conditions. Sudoku, timetables, shift plans, colouring of maps, register allocation.

Trying everything is hopeless. Three ideas make it quick:

1. **Propagate**: after every decision, cross out everywhere what is no longer possible.
2. **Most constrained first** (MRV): take the variable with the fewest options left. If it fails, you want to know *early*.
3. **Backtrack** when there is a contradiction.

```python
puzzle = "8..........36......7..9.2...5...7.......457.....1...3...1....68..85...1..9....4.."
rows = [[9 * r + c for c in range(9)] for r in range(9)]
cols = [[9 * r + c for r in range(9)] for c in range(9)]
boxes = [[9 * (3 * a + i) + 3 * b + j for i in range(3) for j in range(3)] for a in range(3) for b in range(3)]
units = [[u for u in rows + cols + boxes if s in u] for s in range(81)]
peers = [set(sum(units[s], [])) - {s} for s in range(81)]
guesses = 0

def assign(d, s, digit): return all(remove(d, s, x) for x in d[s] if x != digit)
def remove(d, s, digit):
    if digit not in d[s]: return True
    d[s] = d[s].replace(digit, "")
    if not d[s]: return False                                                     # contradiction
    if len(d[s]) == 1 and not all(remove(d, p, d[s]) for p in peers[s]): return False
    for u in units[s]:                                                             # only one place left for it?
        places = [p for p in u if digit in d[p]]
        if not places or len(places) == 1 and not assign(d, places[0], digit): return False
    return True

def search(d):
    global guesses
    if all(len(v) == 1 for v in d): return d
    s = min((s for s in range(81) if len(d[s]) > 1), key=lambda s: len(d[s]))    # most constrained first
    for digit in d[s]:
        guesses += 1
        copy = d[:]
        if assign(copy, s, digit) and (found := search(copy)): return found

d = ["123456789"] * 81
assert all(assign(d, s, c) for s, c in enumerate(puzzle) if c != ".")
solution = "".join(search(d))
for r in range(9): print(puzzle[9 * r:9 * r + 9], " ", solution[9 * r:9 * r + 9])
print(guesses, "guesses, instead of up to 9^60 combinations")
```

```output
8........   812753649
..36.....   943682175
.7..9.2..   675491283
.5...7...   154237896
....457..   369845721
...1...3.   287169534
..1....68   521974368
..85...1.   438526917
.9....4..   796318452
172 guesses, instead of up to 9^60 combinations
```

(After Peter Norvig's famous essay.) This puzzle was published as one of the most difficult in the world.

In practice, you describe the problem and leave the solving to **OR-Tools CP-SAT**, MiniZinc or Z3. They're the most underestimated tools there are: before you write a nested loop for a shift plan, try these.

## Optimising

Now we want not just some solution, but the best.

- **Linear programming**: linear goal, linear conditions. The solution is in a corner of a polyhedron (**simplex**). Millions of variables are possible. Mixtures, transport, networks.
- **Integer** (MIP): NP-complete, but solvers with **branch and bound** are astonishing: solve it with fractions, which gives a *bound*, divide, and discard branches whose bound is worse than what's already found.
- **Local search**: begin with *some* solution, and improve it in small steps. **Simulated annealing** also accepts deteriorations, with falling probability, so that it gets out of dead ends. **Genetic algorithms**: population, crossing, mutation. Good if you have nothing better.

## Opponents: minimax

You choose the best for you, your opponent the worst for you, alternately. **Alpha–beta**: as soon as it's clear that a branch is worse than what you already have, stop there.

```python
wins = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]
def winner(b): return next((b[i] for i, j, k in wins if b[i] != "." and b[i] == b[j] == b[k]), None)

def value(b, me, alpha=-2, beta=2, prune=True):
    """Best result for the player to move: 1 win, 0 draw, -1 loss."""
    global visited
    visited += 1
    if winner(b): return -1
    if "." not in b: return 0
    for i in range(9):
        if b[i] == ".":
            v = -value(b[:i] + me + b[i + 1:], "O" if me == "X" else "X", -beta, -alpha, prune)
            alpha = max(alpha, v)
            if prune and alpha >= beta: break                    # the opponent won't let it get this far
    return alpha

for prune in (False, True):
    visited = 0
    print(f"pruning {prune!s:<5}: value {value('.' * 9, 'X', prune=prune)}, {visited} positions")
```

```output
pruning False: value 0, 549946 positions
pruning True : value 0, 18297 positions
```

Perfect play leads to a draw. Chess programs do the same, plus: evaluation at a limited depth (today a small neural network, **NNUE**), a **transposition table** (positions already calculated), a good move order. Stockfish looks at tens of millions of positions per second.

**Monte Carlo tree search**: for Go, where there's no simple evaluation. Play on where it looks good or has rarely been tried (UCB from the RL chapter). AlphaGo replaced the random games by a neural network.

**Hidden information** (poker): searching for one best move isn't enough; you have to mix. **Counterfactual regret minimisation** approaches the Nash equilibrium.

## Search + learning

Today's pattern: a *network* says what looks promising, and *search* checks and deepens. AlphaZero, AlphaProof, and also language models that try several ways of thinking and choose. "The Bitter Lesson" (Sutton): the two methods which grow with computing power, and so win in the long run, are search and learning.

## Jargon you can now read

| Term | Meaning |
|---|---|
| State space, branching factor | All states; choices per step |
| Admissible heuristic | Never overestimates |
| CSP | Constraint satisfaction problem |
| Arc consistency, propagation | Crossing out the impossible |
| MRV | Most constrained variable first |
| LP, MIP, branch and bound | Linear; integer; dividing with bounds |
| Metaheuristic | General recipe for searching |
| Ply | Half a move |
| MCTS, rollout | Tree from random games; one of them |
| Nash equilibrium | Nobody gains by changing alone |

## Exercises

1. Solve "send + more = money" with constraints.
2. Write the 8-puzzle with A*, once with "number of wrong tiles", once with the sum of distances. Compare the nodes.
3. Shift plan: 5 people, 7 days, 2 shifts, nobody twice a day, no early after late. Describe it for OR-Tools.

<details><summary>Answers</summary>

1. 9567 + 1085 = 10652.
2. The sum of distances is always at least as large as the number of wrong tiles, so more informed, and visits (far) fewer.

</details>

## Going deeper

- *Artificial Intelligence: A Modern Approach*, Russell and Norvig, parts II and III.
- "Solving Every Sudoku Puzzle", Peter Norvig.
- The CP-SAT Primer, Dominik Krupke (GitHub).
- chessprogramming.org.
