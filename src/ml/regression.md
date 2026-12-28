# Linear and logistic regression

The simplest learning model is a straight line, and it contains nearly everything that a large neural network has too: weights, loss, gradient, steps. If you understand this chapter, the rest is enlargement.

## The model

\\[ \hat y = w_1 x_1 + w_2 x_2 + \dots + b = w \cdot x + b \\]

Each feature gets a weight. Price = 3000 × area + 10,000 × rooms + base price.

**Loss**: the mean squared error, \\( L = \frac1n \sum (\hat y_i - y_i)^2 \\). Why squared? Large errors count more, it can be differentiated everywhere, and it's exactly the maximum likelihood if the noise is normally distributed (probability chapter).

## Solving it directly

Set the derivative to zero, and you get the **normal equation**: \\( w = (X^T X)^{-1} X^T y \\). Fine for a few hundred features.

## Gradient descent

The way that also works for billions of parameters:

\\[ w \leftarrow w - \eta \frac{\partial L}{\partial w}, \qquad \frac{\partial L}{\partial w_j} = \frac2n \sum_i (\hat y_i - y_i)\\, x_{ij} \\]

Read it: error × input. If the prediction was too high, and this input was large, make its weight smaller. \\( \eta \\) is the **learning rate**.

**Stochastic** (SGD): don't use all the data for each step, but a small random **batch**. The direction is a bit wrong, but you can take many more steps for the same money. An **epoch** is one pass through all the data.

```python
import random
random.seed(1)

flats = [(a, r, 3.0 * a + 10 * r + 50 + random.gauss(0, 5))                   # price in thousands
         for a, r in ((random.uniform(30, 150), random.randint(1, 5)) for _ in range(200))]

def scale(column):                                                              # mean 0, spread 1
    m = sum(column) / len(column); s = (sum((v - m) ** 2 for v in column) / len(column)) ** 0.5
    return [(v - m) / s for v in column], m, s

def train(xs, ys, rate, epochs=30, batch=10):
    w, b = [0.0] * len(xs[0]), 0.0
    rows = list(zip(xs, ys))
    for _ in range(epochs):
        random.shuffle(rows)
        for i in range(0, len(rows), batch):
            part = rows[i:i + batch]
            errors = [sum(wj * xj for wj, xj in zip(w, x)) + b - y for x, y in part]
            for j in range(len(w)): w[j] -= rate * 2 / len(part) * sum(e * x[j] for e, (x, _) in zip(errors, part))
            b -= rate * 2 / len(part) * sum(errors)
            if abs(b) > 1e9: return None
    return w, b

area, rooms, price = zip(*flats)
print("raw features:", train(list(zip(area, rooms)), price, rate=0.01))
(a, ma, sa), (r, mr, sr) = scale(area), scale(rooms)
w, b = train(list(zip(a, r)), price, rate=0.05)
print(f"scaled: price = {w[0] / sa:.2f} * area + {w[1] / sr:.2f} * rooms + {b - w[0] * ma / sa - w[1] * mr / sr:.0f}")
```

```output
raw features: None
scaled: price = 2.99 * area + 10.27 * rooms + 49
```

With raw features it *explodes*: the area has values around 100, the rooms around 3, and no single learning rate fits both. **Bring features to the same scale.** The same reason returns in deep networks as "normalisation".

## Yes or no: logistic regression

Is a mail spam or not? We want a probability between 0 and 1. So press the line through an S-curve, the **sigmoid**:

\\[ p = \sigma(w \cdot x + b), \qquad \sigma(z) = \frac{1}{1 + e^{-z}} \\]

The loss is **cross-entropy**: \\( -\log p \\) of the *right* answer. If you said 99% and it was right: almost 0. If you said 1% and it was right: 4.6. Being surely wrong is expensive.

And the derivative is, as if by a miracle, the same again: \\( (p - y)\\, x \\).

```python
import math, random
random.seed(2)
spam = ["win money now", "cheap pills now", "win a free prize", "free money", "claim your prize now"]
good = ["lunch at noon", "see you at the meeting", "notes from the meeting", "are you free at noon", "your order is here"]
data = [(t.split(), 1) for t in spam] + [(t.split(), 0) for t in good]

w, b = {}, 0.0
def p(words): return 1 / (1 + math.exp(-(b + sum(w.get(x, 0) for x in words))))
for _ in range(300):
    random.shuffle(data)
    for words, y in data:
        error = p(words) - y
        b -= 0.1 * error
        for x in words: w[x] = w.get(x, 0) - 0.1 * error - 0.001 * w.get(x, 0)       # the last part: L2

for text in ["free money for you", "meeting at noon", "free"]: print(f"{p(text.split()):.2f}  {text}")
order = sorted(w, key=w.get)
print("spam words:", order[-3:], " good words:", order[:3])
```

```output
0.90  free money for you
0.02  meeting at noon
0.80  free
spam words: ['prize', 'now', 'money']  good words: ['noon', 'at', 'order']
```

You can *read* what it has learned. This is a great advantage over larger models.

## Several categories: softmax

For each category a number (**logit**), then turned into probabilities:

\\[ p_k = \frac{e^{z_k}}{\sum_j e^{z_j}} \\]

A language model does exactly this, with a hundred thousand categories: the tokens.

## Regularisation

- **L2** (ridge): add \\( \lambda \sum w^2 \\). Keeps weights small, distributes evenly.
- **L1** (lasso) adds \\( \lambda \sum |w| \\). Makes many weights *exactly* 0 and so selects features.

(From the Bayesian point of view, these are assumptions about which weights are likely beforehand.)

## More than straight lines

Linear means linear in the *weights*. You may feed in \\( x^2 \\), \\( \log x \\), or \\( x_1 \cdot x_2 \\) as features. Thinking these up is called **feature engineering**. Neural networks find them by themselves.

## Jargon you can now read

| Term | Meaning |
|---|---|
| MSE, cross-entropy | The two standard losses |
| Learning rate | Step size |
| SGD, mini-batch, epoch | Steps with parts; one pass |
| Logit | Value before sigmoid or softmax |
| Decision boundary | Where the answer flips |
| Standardising | Mean 0, spread 1 |
| L1, L2, weight decay | Penalties for large weights |
| One-hot | Category as a vector with one 1 |
| Closed form | Directly computable solution |

## Exercises

1. Try learning rates 0.001, 0.05 and 1.2 with the scaled features.
2. Two features are nearly the same (area in m² and in square feet). What happens to the weights?
3. Derive the gradient of the squared error for one weight by yourself.

<details><summary>Answers</summary>

1. Too slow; good; explodes.
2. They can take opposite, huge values, since only the sum counts (**collinearity**). L2 helps. The predictions are nevertheless good, but the weights can no longer be interpreted.

</details>

## Going deeper

- *An Introduction to Statistical Learning*, chapters 3, 4 and 6.
- Andrew Ng's *Machine Learning Specialization*.
