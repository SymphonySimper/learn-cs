# Unsupervised learning

Only data, and no answers. What can one learn from that? Which things belong together, what is unusual, and which few numbers describe something complicated.

## Clustering: k-means

Look for \\( k \\) centres.

1. Choose \\( k \\) points as centres.
2. Each point goes to its nearest centre.
3. Each centre moves to the middle of its points.
4. Repeat until nothing changes.

It always ends, but not always in the best solution. So begin with centres that lie far apart (**k-means++**), and repeat a few times.

```python
import random
random.seed(7)

points = [(random.gauss(cx, 1.6), random.gauss(cy, 0.9)) for cx, cy in [(8, 3), (24, 9), (38, 3)] for _ in range(40)]
def d2(a, b): return ((a[0] - b[0]) / 2) ** 2 + (a[1] - b[1]) ** 2          # characters are twice as high as wide

def kmeans(points, k):
    centres = [random.choice(points)]
    while len(centres) < k:                                                    # k-means++: prefer distant ones
        centres.append(random.choices(points, [min(d2(p, c) for c in centres) for p in points])[0])
    while True:
        groups = [[] for _ in centres]
        for p in points: groups[min(range(k), key=lambda i: d2(p, centres[i]))].append(p)
        new = [(sum(x for x, _ in g) / len(g), sum(y for _, y in g) / len(g)) if g else c for g, c in zip(groups, centres)]
        if new == centres: return centres, groups
        centres = new

for k in range(1, 7):
    best = min((kmeans(points, k) for _ in range(5)), key=lambda r: sum(d2(p, c) for c, g in zip(*r) for p in g))
    print(f"k={k}: spread {sum(d2(p, c) for c, g in zip(*best) for p in g):7.1f}")
    if k == 3: three = best
grid = [[" "] * 46 for _ in range(13)]
for name, g in zip("abc", three[1]):
    for x, y in g: grid[max(0, min(12, round(y)))][max(0, min(45, round(x)))] = name
for x, y in three[0]: grid[round(y)][round(x)] = "#"
print("\n".join("".join(r).rstrip() for r in reversed(grid)))
```

```output
k=1: spread  5863.1
k=2: spread  1916.5
k=3: spread   170.9
k=4: spread   139.5
k=5: spread   118.5
k=6: spread    99.0


                     aaaaaaa
                    a aa#aaaa
                     a    a
                         a a

       b
     bbbbbb                        c cccc
     bbb#bb                       cc  #cc
       bbb                          c ccc c
     b    b                             c
```

How large should \\( k \\) be? The spread always falls, but after the right number hardly any more (the "elbow"). Often there is no right answer: groups are a question of purpose.

k-means assumes round groups of similar size. Others:

- **DBSCAN**: groups are dense regions. Any shape, finds outliers, no \\( k \\).
- **Hierarchical**: always merge the two nearest ones, giving a tree (dendrogram).
- **Gaussian mixture**: a point can belong to several groups ("70% A, 30% B"). Trained with **EM**: alternately estimate membership and parameters.

## Fewer dimensions: PCA

1000 columns, many of which say nearly the same. **Principal component analysis** looks for the directions in which the data vary most, i.e. the eigenvectors of the covariance matrix (linear algebra part). The first 10 directions often contain 95% of the variation.

```python
import random
random.seed(1)
# Five measurements of people that all depend mostly on one thing: how tall they are.
rows = []
for _ in range(300):
    tall = random.gauss(0, 1)
    rows.append([f * tall + random.gauss(0, 0.3) for f in (1.0, 0.9, 0.8, 0.7)] + [random.gauss(0, 0.3)])
n, dims = len(rows), 5
means = [sum(r[j] for r in rows) / n for j in range(dims)]
X = [[r[j] - means[j] for j in range(dims)] for r in rows]
cov = [[sum(r[i] * r[j] for r in X) / n for j in range(dims)] for i in range(dims)]

total = sum(cov[i][i] for i in range(dims))
for number in (1, 2):
    v = [1.0] * dims
    for _ in range(200):                                              # power iteration, as with PageRank
        v = [sum(cov[i][j] * v[j] for j in range(dims)) for i in range(dims)]
        length = sum(x * x for x in v) ** 0.5
        v = [x / length for x in v]
    print(f"direction {number}: {[round(x, 1) + 0.0 for x in v]} explains {length / total:.0%}")
    cov = [[cov[i][j] - length * v[i] * v[j] for j in range(dims)] for i in range(dims)]     # remove it
```

```output
direction 1: [0.6, 0.5, 0.5, 0.4, 0.0] explains 90%
direction 2: [-0.4, -0.3, 0.8, 0.1, -0.1] explains 3%
```

One number instead of five, and 90% of the variation is kept. Used for: compressing, removing noise, drawing, preparing for other methods.

**t-SNE** and **UMAP** draw high-dimensional data in 2D so that neighbours remain neighbours. Beautiful pictures, to be treated with caution: distances *between* the groups and their sizes mean nothing.

**Autoencoder**: a neural network that has to squeeze the input through a narrow point and restore it. PCA with curves.

## Embeddings

Represent things as vectors so that similar ones lie close together. **word2vec** (2013) only learned to predict a word's neighbours, and suddenly: king − man + woman ≈ queen. The principle, "you shall know a word by the company it keeps" (Firth, 1957), goes for products (bought together), songs (heard together), users.

Embeddings are the common currency of modern ML: for search, recommendation, detecting duplicates, as input for other models.

## Recommendations

A gigantic table users × films, 99% empty. **Matrix factorisation**: find for each user and film a vector of, say, 50 numbers, so that their dot product gives the known ratings. Then the empty fields fill themselves. The 50 directions often turn out to be something like "funny–serious", without anybody having said so.

**Cold start**: nothing is known of a new user. **Feedback loop**: you only measure what you yourself recommended. So always show a little that's random (explore).

## Finding outliers

Fraud, broken machines. Describe what's *normal*, and report what doesn't fit: distance to the nearest neighbours, low density, high reconstruction error of an autoencoder, or **isolation forest** (outliers can be separated with few random cuts).

## Jargon you can now read

| Term | Meaning |
|---|---|
| Cluster, centroid | Group; its centre |
| Elbow, silhouette | Ways to choose k |
| EM | Alternately guess memberships and adapt |
| Principal component | Direction of greatest variation |
| Latent | Hidden, not measured directly |
| Embedding | Vector with meaning |
| Cosine similarity | Angle between vectors |
| Collaborative filtering | "People like you also liked …" |
| Manifold | Curved surface on which the data really lie |

## Exercises

1. Do k-means on the colours of a photo with k = 8. What have you built?
2. Why should you scale before PCA?
3. Two crescents interlocked with one another. Why does k-means fail, and which method doesn't?

<details><summary>Answers</summary>

1. A reduction to 8 colours: compression.
2. Otherwise the column with the largest unit wins (millimetres against tonnes).
3. It separates by straight lines between centres. DBSCAN follows the density.

</details>

## Going deeper

- "How to Use t-SNE Effectively" (distill.pub, interactive).
- "The Illustrated Word2vec", Jay Alammar.
- *Mining of Massive Datasets*, Leskovec, Rajaraman and Ullman. Free online.
