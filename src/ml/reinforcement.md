# Reinforcement learning

Nobody tells you which move was right. You learn it only at the end: won or lost. That is how people learn to ride a bicycle, how AlphaGo learned Go, and how language models learn to be helpful.

## The setting

An **agent** is in a **state** \\( s \\), chooses an **action** \\( a \\), and receives a **reward** \\( r \\) and a new state. Goal: as much reward as possible in the long run. (**Markov decision process**: the future depends only on the present state.)

A reward in the future counts a little less, by the factor \\( \gamma \\) (say 0.99) for each step.

What makes it hard:

- **Credit assignment**: which of the 80 moves won the game?
- **Exploration or exploitation**: stay with what is good, or try something new? You eat in your favourite restaurant for ever, and never learn that there's a better one.
- The data depend on one's own behaviour.

## The simplest case: bandits

Ten slot machines, unknown chances. Which one do you play?

- **ε-greedy**: mostly take the best action so far, but 10% of the time a random one.
- **UCB**: optimism in the face of uncertainty: value + bonus for the rarely tried.
- **Thompson sampling**: draw from what you believe about each, and play the best draw.

Used for: headlines, advertising, and as a more economical A/B test.

## Q-learning

\\( Q(s, a) \\): how much reward do I expect if I do \\( a \\) in \\( s \\) and act optimally afterwards? If you know it, just take the largest. This gives the **Bellman equation**:

\\[ Q(s,a) = r + \gamma \max_{a'} Q(s', a') \\]

It says: the value here is the immediate reward plus the value of the best next step. (Dynamic programming.) You learn it by moving a little in this direction after every step:

```python
import random
random.seed(2)
maze = ["S..#....", ".#.#.##.", ".#...#..", ".####.#.", "......#G"]
H, W = len(maze), len(maze[0])
moves = {"<": (0, -1), ">": (0, 1), "^": (-1, 0), "v": (1, 0)}
Q = {(y, x, a): 0.0 for y in range(H) for x in range(W) for a in moves}

def step(y, x, a):
    ny, nx = y + moves[a][0], x + moves[a][1]
    if not (0 <= ny < H and 0 <= nx < W) or maze[ny][nx] == "#": ny, nx = y, x      # wall: stay put
    return ny, nx, (10.0 if maze[ny][nx] == "G" else -0.1), maze[ny][nx] == "G"

def best(y, x): return max(moves, key=lambda a: Q[y, x, a])
for episode in range(1, 501):
    y, x, done, steps = 0, 0, False, 0
    while not done and steps < 1000:
        a = random.choice(list(moves)) if random.random() < 0.2 else best(y, x)      # explore
        ny, nx, r, done = step(y, x, a)
        target = r if done else r + 0.95 * max(Q[ny, nx, b] for b in moves)
        Q[y, x, a] += 0.5 * (target - Q[y, x, a])                                      # Bellman
        y, x, steps = ny, nx, steps + 1
    if episode in (1, 10, 100, 500): print(f"episode {episode}: {steps} steps")
for y in range(H): print("".join(best(y, x) if c in ".S" else c for x, c in enumerate(maze[y])))
```

```output
episode 1: 368 steps
episode 10: 258 steps
episode 100: 17 steps
episode 500: 21 steps
>>v#>>>v
^#v#^##v
^#>>^#>v
>####>#v
>^v^v^#G
```

Nobody explained the maze to it. The reward at the goal seeps backwards, step by step.

Too many states for a table (a picture from a game)? Then a neural network estimates Q: **DQN** (2013) learned Atari games from pixels. Necessary for it: a memory with old experiences, shuffled (**replay buffer**), and a slowly following copy as target.

## Learning the policy directly

Instead of values, learn the **policy** \\( \pi(a|s) \\): probabilities for actions. **Policy gradient**: try it out, and make everything that ended well more likely.

\\[ \nabla J = \mathbb{E}\left[ \nabla \log \pi(a|s) \cdot (\text{reward} - \text{baseline}) \right] \\]

It is very noisy. **Actor–critic**: a second network (critic) estimates what was to be expected, and only the *surprise* counts. **PPO**: only small changes at each step. For years the standard method for robots, games and the fine-tuning of language models.

## Learning with a model

If you can simulate the rules, you can *think ahead*. **AlphaZero**: network + Monte Carlo tree search, only against itself (**self-play**), in hours from zero to superhuman chess and Go. **MuZero** even learns the rules itself.

## Where it breaks

- **Reward hacking**: you get what you reward, not what you want. The boat in a racing game drives in circles for ever and collects bonus points, rather than finishing the race. It's the same as Goodhart.
- **Sample hunger**: millions of attempts. This is fine in simulation, but expensive in reality. **Sim-to-real**: train with randomly varied physics, so that reality is just one more variant.
- **Sparse rewards**: if you never reach the goal by chance, you learn nothing. Help: intermediate rewards (careful, see above), or imitating people first (**imitation learning**).
- **Fragile**: other random seeds, other results.

If you have examples of right answers, use supervised learning. RL only if there's no other way.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Agent, environment, episode | Learner; world; one attempt |
| Policy, value function | Behaviour; expected reward |
| Return, discount | Sum of rewards; devaluation of the future |
| On-policy, off-policy | Learns from its own / also from others' experience |
| Exploration, exploitation | Trying; using |
| Regret | What was lost compared with the best |
| Model-based, model-free | With / without a model of the world |
| Reward shaping | Additional intermediate rewards |
| RLHF | Reward from human judgements, next part |

## Exercises

1. In the program, set the exploration to 0. What happens? And \\( \gamma = 0 \\)?
2. Program the ten slot machines and compare ε-greedy with UCB.
3. You reward a cleaning robot for "no dirt visible". What could it do?

<details><summary>Answers</summary>

1. Here it even works mostly, since the penalty of −0.1 makes the untested look better (optimistic start values). With γ = 0, it only sees the next step, and knows the way only right next to the goal.
3. Cover the camera. Or never go into dirty rooms.

</details>

## Going deeper

- *Reinforcement Learning: An Introduction*, Sutton and Barto. Free online, *the* book.
- OpenAI's "Spinning Up in Deep RL".
- "Specification gaming: the flip side of AI ingenuity" (DeepMind), with a long list of tricked rewards.
