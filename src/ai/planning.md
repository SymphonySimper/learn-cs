# Planning and acting under uncertainty

Searching assumes that you know the rules and that everything works as intended. In reality the robot slips, the bus is late, and you don't know exactly where you are. This chapter: how do you decide sensibly nevertheless?

## Planning with rules

Describe actions by **preconditions** and **effects**, and leave the sequence to the computer (STRIPS, 1971; today PDDL):

```python
from collections import deque

# name: (needed, added, removed)
actions = {
    "go to kitchen":  ({"in hall"}, {"in kitchen"}, {"in hall"}),
    "go to hall":     ({"in kitchen"}, {"in hall"}, {"in kitchen"}),
    "take key":       ({"in kitchen", "key in kitchen"}, {"have key"}, {"key in kitchen"}),
    "unlock door":    ({"in hall", "have key"}, {"door open"}, set()),
    "leave":          ({"in hall", "door open"}, {"outside"}, {"in hall"}),
    "make coffee":    ({"in kitchen"}, {"have coffee"}, set()),
}
def plan(start, goal):
    start = frozenset(start)
    came, queue = {start: None}, deque([start])
    while queue:
        s = queue.popleft()
        if goal <= s:
            steps = []
            while came[s]: s, a = came[s]; steps.append(a)
            return steps[::-1]
        for name, (need, add, remove) in actions.items():
            if need <= s:
                t = frozenset(s - remove | add)
                if t not in came: came[t] = (s, name); queue.append(t)

start = {"in hall", "key in kitchen"}
print(plan(start, {"outside"}))
print(plan(start, {"outside", "have coffee"}))
```

```output
['go to kitchen', 'take key', 'go to hall', 'unlock door', 'leave']
['go to kitchen', 'take key', 'make coffee', 'go to hall', 'unlock door', 'leave']
```

Nobody wrote down that you have to go to the kitchen first. It follows. Used in games (GOAP), logistics, for space probes. Real planners work out heuristics by themselves: they solve the problem *without* the negative effects.

## Uncertain results: MDPs

If actions only work with a certain probability, a *plan* (list) isn't enough; you need a **policy**: what do I do in *each* state? With the rules known, dynamic programming solves it, **value iteration**:

\\[ V(s) \leftarrow \max_a \sum_{s'} P(s'|s,a)\\, \big( r + \gamma V(s') \big) \\]

```python
world = ["...G", ".#.X", "...."]                                  # G: +1, X: -1, # wall
H, W = 3, 4
moves = {"^": (-1, 0), ">": (0, 1), "v": (1, 0), "<": (0, -1)}
turn = {"^": "<>", "v": "<>", "<": "^v", ">": "^v"}

def solve(slip, cost):
    V = {(r, c): 0.0 for r in range(H) for c in range(W) if world[r][c] != "#"}
    go = lambda s, m: t if (t := (s[0] + moves[m][0], s[1] + moves[m][1])) in V else s
    def worth(s, m): return cost + (1 - slip) * V[go(s, m)] + sum(slip / 2 * V[go(s, k)] for k in turn[m])
    for _ in range(200):
        V = {s: {"G": 1.0, "X": -1.0}.get(world[s[0]][s[1]]) or max(worth(s, m) for m in moves) for s in V}
    return ["".join(world[r][c] if world[r][c] in "GX#" else max(moves, key=lambda m: worth((r, c), m))
                    for c in range(W)) for r in range(H)]

for name, slip, cost in [("sure-footed", 0.0, -0.04), ("slippery floor", 0.2, -0.04), ("slippery, every step hurts", 0.2, -2.0)]:
    print(f"{name}:", *solve(slip, cost), sep="\n  ")
```

```output
sure-footed:
  >>>G
  ^#^X
  ^>^<
slippery floor:
  >>>G
  ^#^X
  ^<<<
slippery, every step hurts:
  >>>G
  ^#>X
  >>>^
```

Look at the cells beside `X`. On a slippery floor, it walks away from the danger, even makes a detour. If each step hurts, it takes the shortest way, and even jumps into the pit. The same rules, other numbers, another character.

(Reinforcement learning is the same problem *without* knowing \\( P \\) and \\( r \\).)

## Where am I? Filters

You don't see the state directly, only noisy sensors. So keep a **distribution** over all possibilities (*belief*), and update it with Bayes, in two alternating steps:

1. **Predict**: I moved → shift the distribution, make it blurrier.
2. **Correct**: I measured something → multiply by how well it fits, normalise.

```python
corridor = "D..D.....D"                                             # a robot sees only: door or wall
belief = [1 / len(corridor)] * len(corridor)

def sense(belief, seen, right=0.9):
    b = [p * (right if corridor[i] == seen else 1 - right) for i, p in enumerate(belief)]
    return [p / sum(b) for p in b]
def move(belief, exact=0.8):                                         # one to the right, sometimes 0 or 2
    n = len(belief)
    return [exact * belief[i - 1] + 0.1 * belief[i] + 0.1 * belief[i - 2] for i in range(n)]        # circular

def show(text): print(f"{text:<12}", " ".join(f"{round(100 * p):>3}" for p in belief))
print(f"{'':<12}", " ".join(f"{c:>3}" for c in corridor))
belief = sense(belief, "D"); show("sees door")
for seen in "..D":
    belief = move(belief); show("moves")
    belief = sense(belief, seen); show("sees " + ("door" if seen == "D" else "wall"))
```

```output
               D   .   .   D   .   .   .   .   .   D
sees door     26   3   3  26   3   3   3   3   3  26
moves         24  24   5   5  22   5   3   3   3   5
sees wall      4  35   8   1  31   8   4   4   4   1
moves          1   7  29  10   5  26  10   5   4   4
sees wall      0   8  34   1   5  30  11   5   5   1
moves          1   1  10  28   5   7  26  12   6   5
sees door      2   0   3  68   1   2   7   3   2  11
```

After four looks, the robot is fairly sure where it is, although no single one was unambiguous.

- **Kalman filter**: the same, if everything is normally distributed. Then two numbers per quantity (mean, uncertainty) are enough. Took Apollo to the Moon, and is in every phone (GPS + motion sensors).
- **Particle filter**: thousands of guesses as points. For complicated distributions.
- **Hidden Markov model**: the discrete version, with **Viterbi** for the most probable path. Speech recognition for decades.

## Deciding

**Expected utility**: probability × benefit, summed, and take the maximum. Benefit isn't money: the second million is worth less than the first.

**Value of information**: what would I pay to know it beforehand? At most the difference between deciding with and without the knowledge. This is a useful question for every A/B test.

**Several agents**: game theory. In the **prisoner's dilemma**, everyone acts sensibly for themselves, and all lose. If it's repeated, cooperation can be worthwhile ("tit for tat"). **Mechanism design** turns it round: which rules make honesty the best strategy? In the second-price auction, it is to bid the true value. Advertising auctions come from here.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Precondition, effect | What must hold; what changes |
| Policy | Action for each state |
| MDP, POMDP | Uncertain effects; state also invisible |
| Value iteration | Calculating values until they no longer change |
| Belief state | Distribution over states |
| Bayes filter, Kalman, particle | Predict and correct; normally distributed; with points |
| Sensor fusion | Combining several sources |
| Utility | Benefit |
| Replanning, MPC | Making a new plan at every step |

## Exercises

1. In the first program, let the plan contain "coffee" only outside. What's missing in the actions?
2. In the value iteration, set γ = 0.5. How does the behaviour change?
3. Write a one-dimensional Kalman filter: mean = weighted average according to the uncertainties.

<details><summary>Answers</summary>

3. `k = p / (p + r); x += k * (z - x); p *= 1 - k`, and when moving `x += u; p += q`.

</details>

## Going deeper

- *Artificial Intelligence: A Modern Approach*, part IV.
- *Probabilistic Robotics*, Thrun, Burgard and Fox.
- *Kalman and Bayesian Filters in Python*, Roger Labbe. Free online, wonderfully explained.
- *Algorithms for Decision Making*, Kochenderfer et al. Free online.
