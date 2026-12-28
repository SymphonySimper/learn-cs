# What learning means

How would you write a program that recognises a cat? `if ears.are_pointed()`? You can't write down the rules, although every child knows them. **Machine learning** turns the matter around: instead of rules, you give *examples*, and the computer looks for the rules itself.

```text
ordinary program:   rules + data      -> answers
machine learning:   answers + data    -> rules
```

All programs in this part are plain Python, with no libraries. That is slow, but nothing stays hidden.

## The four ingredients

1. **Data**: pairs (input \\( x \\), desired answer \\( y \\)).
2. **Model**: a function \\( f_\theta(x) \\) with adjustable numbers \\( \theta \\), the **parameters**.
3. **Loss**: how wrong is it? This is one number.
4. **Optimiser**: turn the parameters so that the loss gets smaller.

Everything in this part is a variation of it, from the straight line to the language model.

## Kinds of learning

- **Supervised**: the examples come with answers. In *regression*, the answer is a number (a price). In *classification*, it is a category (spam or not).
- **Unsupervised**: only inputs. Find groups, structure, outliers.
- **Self-supervised**: make the answers out of the data itself: "what's the next word?" Needs no labels, so *all* text on the internet becomes training data.
- **Reinforcement**: act, and get a reward from time to time.

## The aim is not the training data

Learning by heart is easy: a table. What we want is to be right on **new** data: **generalisation**. That is the heart of the entire field.

```python
import random
random.seed(4)

def truth(x): return 0.5 * x + 2
def sample(n): return [(x, truth(x) + random.gauss(0, 1)) for x in (random.uniform(0, 10) for _ in range(n))]
train, test = sample(20), sample(200)

def memorise(x): return min(train, key=lambda p: abs(p[0] - x))[1]      # the nearest known example
def average(x): return sum(y for _, y in train) / len(train)            # ignores the input
def line(points):
    n = len(points); mx = sum(x for x, _ in points) / n; my = sum(y for _, y in points) / n
    slope = sum((x - mx) * (y - my) for x, y in points) / sum((x - mx) ** 2 for x, _ in points)
    return lambda x: my + slope * (x - mx)

def error(f, data): return sum((f(x) - y) ** 2 for x, y in data) / len(data)
for name, f in [("always the average", average), ("learned by heart", memorise), ("straight line", line(train))]:
    print(f"{name:<20} on training data {error(f, train):.2f}   on new data {error(f, test):.2f}")
```

```output
always the average   on training data 4.08   on new data 3.19
learned by heart     on training data 0.00   on new data 2.46
straight line        on training data 1.13   on new data 1.33
```

- *Always the average* is too simple: **underfitting**. It is bad everywhere.
- *Learned by heart* is perfect on the training data, and worse on new data: it has learned the *noise* too. **Overfitting**.
- The *line* makes errors while training, and is the best where it counts.

(No model gets below about 1.0 here: that is the noise that was mixed in. This is the **irreducible error**.)

## Bias and variance

The error on new data consists of three parts:

\\[ \text{error} = \text{bias}^2 + \text{variance} + \text{noise} \\]

**Bias**: the model *cannot* express it. **Variance**: other training data would have given an entirely different result. A more powerful model lowers the first and raises the second. Against variance help more data, or **regularisation** (making complicated solutions expensive).

(Very large neural networks behave surprisingly: beyond the point at which they can learn everything by heart, they get *better* again. This is called **double descent**. Why exactly is still being researched.)

## Dividing the data

- **Training**: the data the model learns from.
- **Validation**: for choosing between models and settings.
- **Test**: used only *once*, at the very end.

If you look at the test data again and again and keep improving, you are fitting to them, and the number becomes a lie.

**Leakage** is the most common mistake in practice: information that would not be there in real use. The same patient in training and test; a column that was only filled in *after* the diagnosis; random splitting of time series, so that the model knows the future. If a result is too good to be true, look for the leak.

## No free lunch

Averaged over *all conceivable* problems, no method is better than guessing (Wolpert). Learning is only possible because the world has structure. Each method brings its assumptions along (**inductive bias**): "nearby is similar", "it's a straight line", "it doesn't matter where in the picture the cat is". Choosing a method means choosing assumptions.

## When not

- If the rules are known: write them down. Tax law is no learning problem.
- If a mistake is expensive and cannot be explained.
- If there are no data, or only distorted ones. The model learns *what is in them*, including the prejudices.
- Begin with a **baseline**: "always the most frequent", or a rule. Astonishingly often it's enough.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Feature, label | Input quantity; desired answer |
| Parameter, weight | What is learned |
| Hyperparameter | What *you* set |
| Training, inference | Learning; using |
| Generalisation | Being right on new data |
| Over-/underfitting | Learned by heart / too simple |
| Regularisation | Penalising complexity |
| Ground truth | What is really right |
| i.i.d. | Independent and from the same distribution: the usual assumption |
| Distribution shift | The world has changed since training |

## Exercises

1. Change the 20 training examples to 2000. Which model benefits?
2. A model recognises tanks with 100% accuracy, and fails in the field. All tank photos were taken in cloudy weather. What has happened?
3. A hospital predicts the risk of death from pneumonia, and finds that asthma patients have a *lower* risk. Should they be sent home?

<details><summary>Answers</summary>

1. The line only a little, as it was nearly right. Learning by heart stays bad, because it still copies the noise of *one* neighbour (the mean of 20 neighbours would be good).
2. It has learned the weather. (The story is probably a legend, but the error is real.)
3. No! They have a lower risk because they are *treated immediately in intensive care*. The model describes the hospital, not the disease. (A real case.)

</details>

## Going deeper

- *An Introduction to Statistical Learning*, James et al. Free online. The best start.
- "A Few Useful Things to Know About Machine Learning", Pedro Domingos.
- *Patterns, Predictions, and Actions*, Hardt and Recht. Free online.
