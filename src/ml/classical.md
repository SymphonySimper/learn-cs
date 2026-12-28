# Trees, neighbours, SVMs and Bayes

Not everything is a neural network. For **tables**, i.e. for most data in companies, the methods in this chapter are often better, faster and easier to understand.

## Nearest neighbours (kNN)

Look for the \\( k \\) most similar examples and take the majority. There is no training at all. Weaknesses: slow when asking (→ k-d tree, HNSW), everything depends on the distance measure (scale the features!), and in many dimensions everything is about equally far from everything (**curse of dimensionality**).

## Naive Bayes

Bayes' rule, with the bold assumption that all features are independent: \\( P(\text{spam}|\text{words}) \propto P(\text{spam}) \prod P(\text{word}|\text{spam}) \\). The assumption is wrong and the result is nevertheless useful. Only needs counting. A great baseline for texts.

## Decision trees

"Income over 50,000? Yes → older than 30? …" A tree is a series of questions like these. Which question comes first? The one that separates the groups best. This is measured by **entropy** or **Gini impurity**, which say how mixed the groups still are afterwards.

A single deep tree learns everything by heart. The solution is the most successful idea in classical ML: **many of them**.

## Random forest

Train 500 trees, each on a random selection of rows and, for each question, of columns. Then they vote. Each makes different mistakes, and these average out. There are hardly any settings to choose, and there is hardly any overfitting.

## Gradient boosting

Train *one after another*: each new, small tree learns the **errors** of the ones before it.

```python
import random
random.seed(3)

def make(n):                                                   # a rule with a jump, a slope and an interaction
    rows = [[random.uniform(0, 10), random.uniform(0, 10), random.uniform(0, 10)] for _ in range(n)]
    return rows, [(5 if a > 4 else 0) + (b if c > 5 else 0) + random.gauss(0, 0.5) for a, b, c in rows]

def mean(v): return sum(v) / len(v)
def grow(X, y, depth):
    if depth == 0 or len(y) < 10: m = mean(y); return lambda x: m
    best = None
    for j in range(len(X[0])):
        order = sorted(range(len(y)), key=lambda i: X[i][j])
        left, right, total = 0.0, sum(y), len(y)
        for k, i in enumerate(order[:-1], 1):                   # try every cut, updating the sums as we go
            left += y[i]; right -= y[i]
            gain = left * left / k + right * right / (total - k)     # larger = less variance left over
            if best is None or gain > best[0]: best = (gain, j, (X[i][j] + X[order[k]][j]) / 2)
    _, j, cut = best
    L = [i for i in range(len(y)) if X[i][j] < cut]; R = [i for i in range(len(y)) if X[i][j] >= cut]
    if not L or not R: m = mean(y); return lambda x: m
    a = grow([X[i] for i in L], [y[i] for i in L], depth - 1)
    b = grow([X[i] for i in R], [y[i] for i in R], depth - 1)
    return lambda x: a(x) if x[j] < cut else b(x)

def forest(X, y, trees=30, depth=8):
    all_ = []
    for _ in range(trees):
        pick = [random.randrange(len(y)) for _ in y]             # draw with replacement
        all_.append(grow([X[i] for i in pick], [y[i] for i in pick], depth))
    return lambda x: mean([t(x) for t in all_])

def boost(X, y, rounds=60, depth=2, rate=0.3):
    base, trees = mean(y), []
    left_over = [v - base for v in y]
    for _ in range(rounds):
        t = grow(X, left_over, depth)                            # learn what is still wrong
        trees.append(t)
        left_over = [r - rate * t(x) for r, x in zip(left_over, X)]
    return lambda x: base + rate * sum(t(x) for t in trees)

X, y = make(400); Xt, yt = make(400)
def error(f, X, y): return mean([(f(x) - v) ** 2 for x, v in zip(X, y)])
for name, f in [("one deep tree", grow(X, y, 12)), ("forest", forest(X, y)), ("boosting", boost(X, y))]:
    print(f"{name:<14} training {error(f, X, y):.2f}   new data {error(f, Xt, yt):.2f}")
```

```output
one deep tree  training 0.10   new data 0.87
forest         training 0.14   new data 0.65
boosting       training 0.20   new data 0.56
```

**XGBoost, LightGBM, CatBoost** are this program, made extremely fast. If you have a table and want a prediction, begin here. They win most competitions on tabular data to this day. They need no scaling, and cope with missing values.

## Support vector machines

Among all the lines that separate two groups, choose the one with the **widest margin**. Only the points at the edge count, the *support vectors*.

The **kernel trick**: if no straight line separates them, map the data into a higher dimension, where one does. And you never need to calculate this mapping, only the dot products there, for which there is a short formula. For the RBF kernel, the space even has infinitely many dimensions. Before deep learning, this was the best there was. Today it is of interest when there is little data.

## Which when?

| Data | First try |
|---|---|
| Table | gradient boosting |
| Table, must be explained | logistic regression, small tree |
| Pictures, sound, text | pretrained neural network |
| Very little data | regularised linear, SVM, kNN |
| Baseline for texts | naive Bayes, or logistic regression with TF-IDF |

## Why did it decide that?

- **Feature importance**: shuffle one column, and see how much worse the model gets. (This is called **permutation importance**.)
- **SHAP**: distributes a prediction fairly over the features (Shapley values, from game theory).

But: importance is *not cause*. Umbrellas predict rain, and do not make it.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Ensemble | Many models together |
| Bagging / boosting | Independent, averaged / one after another, on the errors |
| Weak learner | Slightly better than guessing |
| Gini, information gain | Measures for a good question |
| Pruning | Cutting trees back |
| Kernel | Dot product in another space |
| Margin, support vector | Distance to the edge; points on it |
| Parametric / non-parametric | Fixed size / grows with the data |
| Tabular data | Rows and columns |

## Exercises

1. In the program, set `rounds` to 5, 60 and 1000. Watch both numbers.
2. Why does a forest hardly overfit with more trees, while boosting does?
3. Write kNN, and compare it on the same data. Then add ten columns of pure chance.

<details><summary>Answers</summary>

2. In a forest, more trees only make the average more stable. In boosting, each new tree goes on fitting, eventually to the noise. So stop when the validation error rises (**early stopping**).
3. The random columns ruin the distance. Trees ignore them.

</details>

## Going deeper

- *The Elements of Statistical Learning*, Hastie, Tibshirani and Friedman. Free online.
- "Why do tree-based models still outperform deep learning on tabular data?", Grinsztajn et al.
- scikit-learn's user guide: a textbook in itself.
