# Training deep networks

Deep networks were known from the 1980s, but they could not be trained. What was missing was data, computing power, and a handful of tricks. This chapter is about the tricks.

## The problem: vanishing gradients

Backpropagation multiplies derivatives, one factor for each layer. If each is 0.5, after 30 layers a billionth is left: the first layers learn nothing. If each is 2, it explodes.

```python
import math, random
random.seed(0)

def spread(v): return (sum(x * x for x in v) / len(v)) ** 0.5
def deep(width, layers, scale, act, residual=False):
    x = [random.gauss(0, 1) for _ in range(width)]
    out = []
    for i in range(layers):
        y = [act(sum(random.gauss(0, scale) * v for v in x)) for _ in range(width)]
        x = [a + 0.1 * b for a, b in zip(x, y)] if residual else y
        if i % 10 == 9: out.append(f"{spread(x):9.2g}")
    return " ".join(out)

n = 64
relu = lambda v: max(0.0, v)
print("strength of the signal after 10, 20, 30 layers")
print("weights too small   ", deep(n, 30, 0.5 / n ** 0.5, relu))
print("weights too large   ", deep(n, 30, 3.0 / n ** 0.5, relu))
print("He initialisation   ", deep(n, 30, (2.0 / n) ** 0.5, relu))
print("with residual paths ", deep(n, 30, (2.0 / n) ** 0.5, relu, residual=True))
```

```output
strength of the signal after 10, 20, 30 layers
weights too small      2.6e-05   7.2e-10   2.1e-14
weights too large      9.3e+02   2.2e+06   1.9e+09
He initialisation            1      0.44      0.55
with residual paths        1.2       1.9       2.9
```

Four answers, used together today:

1. **Activation**: use ReLU rather than sigmoid. Its derivative is 1, not at most 0.25.
2. **Initialisation**: random weights whose spread is exactly such that the signal keeps its strength. For ReLU: \\( \sqrt{2/n} \\) (He). *All zeros* would be fatal: all neurons would then learn the same thing for ever.
3. **Normalisation**: bring the values back to mean 0 and spread 1 between the layers. **BatchNorm** across the batch (pictures), **LayerNorm** within an example (transformers).
4. **Residual connections**: \\( y = x + f(x) \\) instead of \\( y = f(x) \\). The layer only needs to learn the *change*, and the gradient has a motorway past everything. ResNet (2015) went from 20 to 152 layers with it. Every large network has it.

## Optimisers

- **Momentum**: the step behaves like a ball rolling downhill. Averages the direction over the last steps, damps zigzagging.
- **Adam**: additionally its own step size for each weight, according to how large its gradients usually are. Works almost everywhere without tuning. **AdamW** (with correct weight decay) is the standard.

```python
def f(x, y): return 0.5 * x * x + 25 * y * y                       # a long, narrow valley
def grad(x, y): return x, 50 * y

def sgd(rate, steps, beta=0.0):
    p, v = [10.0, 1.0], [0.0, 0.0]
    for _ in range(steps):
        g = grad(*p)
        v = [beta * a + b for a, b in zip(v, g)]
        p = [a - rate * b for a, b in zip(p, v)]
    return f(*p)

def adam(rate, steps, b1=0.9, b2=0.999):
    p, m, s = [10.0, 1.0], [0.0, 0.0], [0.0, 0.0]
    for t in range(1, steps + 1):
        g = grad(*p)
        m = [b1 * a + (1 - b1) * b for a, b in zip(m, g)]            # mean of the gradients
        s = [b2 * a + (1 - b2) * b * b for a, b in zip(s, g)]        # mean of their squares
        p = [a - rate * (mi / (1 - b1 ** t)) / ((si / (1 - b2 ** t)) ** 0.5 + 1e-8) for a, mi, si in zip(p, m, s)]
    return f(*p)

for steps in (20, 100):
    print(f"{steps:>3} steps: SGD {sgd(0.03, steps):.2g}, momentum {sgd(0.03, steps, 0.8):.2g}, Adam {adam(0.5, steps):.2g}")
```

```output
 20 steps: SGD 15, momentum 0.76, Adam 2
100 steps: SGD 0.11, momentum 6.5e-09, Adam 0.0014
```

## The learning rate

This is the most important number. If it is too large, the loss explodes. If it is too small, training takes for ever. The usual way is a **warm-up** (rise from 0 during the first few percent) and then a fall along a cosine. To find a good value, raise it from tiny to large over a few hundred steps, and take a bit less than where the loss is falling fastest.

**Batch size**: larger = calmer gradients and better utilisation of the GPU. If you double it, the learning rate can grow too (rule of thumb: linear for SGD, by the root for Adam).

## Against overfitting

These help, with the most effective first:

1. **Get more data.**
2. **Augmentation**: mirror, crop, recolour pictures. The cat remains a cat.
3. **Transfer**: start with a *pretrained* network.
4. **Weight decay.**
5. **Dropout**: switch off 10–50% of the neurons at random at each step. None may rely on a single other one.
6. **Early stopping**: keep the state in which the validation error was the lowest.

## Transfer learning

Hardly anybody trains from scratch. Take a network that has seen millions of pictures, replace the last layer, and train it on your 500 pictures: **fine-tuning**. The early layers (edges, textures, shapes) are useful to everyone. This one step has made deep learning practical for small projects.

## If it isn't learning

Karpathy's recipe, shortened:

1. **Look at the data.** With your own eyes, hundreds of examples. Look at them after the preprocessing too.
2. **Overfit one single batch.** If the loss doesn't go to 0 on 10 examples, there's a *bug*, and no setting will help.
3. Check the **initial loss**: with 10 classes, it should be \\( -\ln(1/10) = 2.3 \\).
4. Change one thing at a time. Fixed random seeds.
5. Only then add regularisation.

| Symptom | Suspect |
|---|---|
| NaN | learning rate too large, log(0), division by 0 |
| Loss stands still | rate too small, gradients cut off, labels shuffled |
| Training good, validation bad | overfitting, or different preprocessing |
| Better in validation than in training | dropout (normal), or a leak |
| Falls, then sudden peaks | rate too large, broken data; **gradient clipping** |

Networks fail *silently*. No error message says that you have swapped the axes. It only learns 3% worse.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Vanishing / exploding gradient | Shrinks / grows with depth |
| Skip connection, residual | Path past the layer |
| BatchNorm, LayerNorm | Bringing to the same scale |
| Warm-up, cosine schedule | Course of the learning rate |
| Dropout | Randomly switching off |
| Checkpoint | Saved state |
| Backbone, head | Pretrained trunk; the new last layer |
| Frozen | Not trained further |
| Ablation | Leave something out and see what is missing |

## Exercises

1. Why may you not start with all weights at 0? And why is 0 all right for the bias?
2. In the first program, replace ReLU by `math.tanh`, with the spread \\( 1/\sqrt n \\).
3. You have 200 labelled X-ray pictures. What do you do?

<details><summary>Answers</summary>

1. All neurons in a layer calculate the same and get the same gradient; they stay identical. The random weights already break this symmetry, so the bias doesn't have to.
3. Pretrained network (best on medical pictures), freeze the trunk, train a new head, strong but *sensible* augmentation (don't mirror: the heart is on the left), cross-validation by patient.

</details>

## Going deeper

- "A Recipe for Training Neural Networks", Andrej Karpathy. Compulsory reading.
- "Deep Residual Learning for Image Recognition", He et al., 2015.
- *Deep Learning Tuning Playbook* (Google, GitHub).
- fast.ai, *Practical Deep Learning for Coders*: free, from the application downwards.
