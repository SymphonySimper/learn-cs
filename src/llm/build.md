# Build your own GPT

Here is a complete GPT, with automatic differentiation, attention, training and writing. It uses no library. It learns to invent names. The large models work in the same way. They have more layers, longer vectors, more data and a great deal of engineering for speed.

Read it slowly from top to bottom. Each part comes from an earlier chapter.

```python
import math, random
random.seed(42)

names = """emma olivia ava isabella sophia mia amelia ella aria mila luna sofia layla nora hazel ellie lily nova
violet aurora stella zoe hannah leah lucy anna alice clara eva naomi elena maya ruby sarah liam noah oliver elijah
james william henry lucas theo jack levi alexander daniel samuel leo owen ethan jacob logan aiden adam ezra
aaron eli isaac luca miles nolan caleb adrian julian simon marcus martin""".split()
chars = ["."] + sorted(set("".join(names)))                     # "." marks beginning and end
code = {c: i for i, c in enumerate(chars)}

# --- Numbers that remember where they came from (neural networks chapter) -----------------------------
class V:
    __slots__ = ("x", "g", "parents", "local")
    def __init__(self, x, parents=(), local=()): self.x, self.g, self.parents, self.local = x, 0.0, parents, local
    def __add__(self, o): return V(self.x + o.x, (self, o), (1.0, 1.0))
def dot(a, b): return V(sum(p.x * q.x for p, q in zip(a, b)), (*a, *b), (*[q.x for q in b], *[p.x for p in a]))
def scale(a, k): return V(a.x * k, (a,), (k,))
def relu(a): return V(max(0.0, a.x), (a,), (float(a.x > 0),))
def softmax(row):
    top = max(v.x for v in row); e = [math.exp(v.x - top) for v in row]; s = sum(e); p = [v / s for v in e]
    return [V(p[i], row, [p[i] * ((i == j) - p[j]) for j in range(len(p))]) for i in range(len(p))]
def minus_log(p): return V(-math.log(p.x), (p,), (-1 / p.x,))
def backward(loss):
    order, seen, stack = [], set(), [(loss, False)]
    while stack:
        v, finished = stack.pop()
        if finished: order.append(v); continue
        if id(v) in seen: continue
        seen.add(id(v)); stack.append((v, True)); stack.extend((p, False) for p in v.parents)
    loss.g = 1.0
    for v in reversed(order):
        for p, d in zip(v.parents, v.local): p.g += d * v.g

# --- The model ---------------------------------------------------------------------------------------
D, CONTEXT, HEADS, LAYERS = 16, 12, 2, 1
def matrix(rows, cols, spread=0.1): return [[V(random.gauss(0, spread)) for _ in range(cols)] for _ in range(rows)]
token_table, place_table = matrix(len(chars), D), matrix(CONTEXT, D)
layers = [{k: matrix(*shape) for k, shape in dict(q=(D, D), k=(D, D), v=(D, D), out=(D, D), up=(4 * D, D), down=(D, 4 * D)).items()}
          for _ in range(LAYERS)]
to_logits = matrix(len(chars), D)
weights = [w for m in [token_table, place_table, to_logits, *(m for l in layers for m in l.values())] for row in m for w in row]

def times(m, x): return [dot(row, x) for row in m]
def norm(x):                                                    # RMSNorm, treating the size as a constant
    size = (sum(v.x ** 2 for v in x) / len(x) + 1e-5) ** 0.5
    return [scale(v, 1 / size) for v in x]
def add(a, b): return [p + q for p, q in zip(a, b)]

def forward(token, place, memory):
    """One token in, scores for the next one out. memory: keys and values of the earlier tokens."""
    x = add(token_table[token], place_table[place])
    for layer, (keys, values) in zip(layers, memory):
        n = norm(x)
        q = times(layer["q"], n); keys.append(times(layer["k"], n)); values.append(times(layer["v"], n))
        mixed, size = [], D // HEADS
        for h in range(HEADS):                                  # attention: who matters to me?
            part = slice(h * size, (h + 1) * size)
            w = softmax([scale(dot(q[part], k[part]), size ** -0.5) for k in keys])
            mixed += [dot(w, [v[i] for v in values]) for i in range(h * size, (h + 1) * size)]
        x = add(x, times(layer["out"], mixed))                  # residual connection
        x = add(x, times(layer["down"], [relu(v) for v in times(layer["up"], norm(x))]))   # think it over
    return times(to_logits, norm(x))
def empty(): return [([], []) for _ in layers]

# --- Training: guess the next character (Adam, training chapter) ---------------------------------------
print(f"{len(names)} names, {len(chars)} tokens, {len(weights)} weights; pure guessing: loss {math.log(len(chars)):.2f}")
m1, m2, STEPS, recent = [0.0] * len(weights), [0.0] * len(weights), 600, []
for step in range(STEPS):
    ids = [code[c] for c in "." + random.choice(names) + "."]
    memory, losses = empty(), []
    for i in range(len(ids) - 1):
        p = softmax(forward(ids[i], i, memory))
        losses.append(minus_log(p[ids[i + 1]]))
    loss = scale(V(sum(l.x for l in losses), losses, [1.0] * len(losses)), 1 / len(losses))
    backward(loss)
    rate = 0.01 * (1 - step / STEPS)
    for i, w in enumerate(weights):
        m1[i] = 0.9 * m1[i] + 0.1 * w.g; m2[i] = 0.99 * m2[i] + 0.01 * w.g ** 2
        w.x -= rate * (m1[i] / (1 - 0.9 ** (step + 1))) / ((m2[i] / (1 - 0.99 ** (step + 1))) ** 0.5 + 1e-8)
        w.g = 0.0
    recent.append(loss.x)
    if step + 1 in (50, 200, 600): print(f"step {step + 1:>4}: loss {sum(recent[-50:]) / 50:.2f}")

# --- Writing ------------------------------------------------------------------------------------------
def write(temperature):
    memory, token, word = empty(), 0, ""
    for place in range(CONTEXT):
        logits = [v.x / temperature for v in forward(token, place, memory)]
        top = max(logits)
        token = random.choices(range(len(chars)), [math.exp(v - top) for v in logits])[0]
        if token == 0: break
        word += chars[token]
    return word
for t in (0.5, 1.0, 2.0): print(f"temperature {t}:", " ".join(write(t) for _ in range(8)))
```

```output
68 names, 26 tokens, 4096 weights; pure guessing: loss 3.26
step   50: loss 2.83
step  200: loss 2.49
step  600: loss 2.06
temperature 0.5: ama lala aara ale ala ele aman lana
temperature 1.0: ajyly cara nta tuyl mana lana mara maccle
temperature 2.0: n jcuov tmchy hsmafeu emheaaalcyep muxt mdavn jymla
```

Nobody told it what a vowel is. The names it writes are mostly not in the list, and yet, at a low temperature, they can be pronounced. (With a hot sampler it babbles.)

## What to notice

- **`memory` is the KV cache.** At each step, only the *new* token is calculated, and it looks at the stored keys and values of the others. In training, it also guarantees that no token looks into the future.
- **There is only one place where tokens talk to one another**: attention. The feed-forward network works on each by itself.
- **The loss at the beginning** is what you'd expect with pure guessing, ln(number of tokens). If it isn't, there's a bug.
- **Temperature** changes only the last step, not the model.

## From here to a real one

| Here | There |
|---|---|
| characters | tokens, about 100,000 |
| 16 numbers per token | several thousand |
| 1 layer | 30–100 |
| thousands of weights | billions to trillions |
| single numbers | matrices on GPUs, whole batches |
| one name per step | millions of tokens per step |
| seconds | weeks on thousands of GPUs |

The algorithm on this page is the same.

## Exercises

1. Set `LAYERS = 0`. What kind of model is it then?
2. Remove the residual connection around the attention. What does the loss do?
3. Use a list of your own: towns, plants, function names from your own code.
4. Write the training part in PyTorch with real batches, and train on a book.

<details><summary>Answers</summary>

1. The next character depends only on the present one (and its position): practically the bigram model from the sequences chapter.

</details>

## Going deeper

- "Let's build GPT: from scratch, in code, spelled out", Andrej Karpathy (video), and his `nanoGPT` and `microgpt`, on which this chapter is modelled.
- *Build a Large Language Model (From Scratch)*, Sebastian Raschka.
