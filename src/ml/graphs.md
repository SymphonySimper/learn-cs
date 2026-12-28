# Recommenders and learning on graphs

Two topics that belong together, since the first is a special case of the second: who likes what is a graph of people and things.

## Recommending

Shops, music, videos, news, adverts, "people you may know". Economically, it's one of the most important uses of ML.

### Two sources

- **Content-based**: "you read about sailing; here's another text about sailing." Works for new items. Never surprises.
- **Collaborative**: "people who liked what you like also liked …" Knows nothing of the content. Surprises. Helpless with anything new (**cold start**).

### Matrix factorisation

A table of users × items, 99% empty. Assume that a few hidden properties explain everything. Give each user \\( u \\) and each item \\( i \\) a short vector, so that their dot product gives the known values. These vectors are learned by gradient descent:

```python
import random
random.seed(5)

ratings = {("ada", "Alien"): 5, ("ada", "Blade Runner"): 5, ("ada", "Notting Hill"): 1, ("ben", "Alien"): 4, ("ben", "Matrix"): 5,
           ("ben", "Love Actually"): 1, ("cleo", "Notting Hill"): 5, ("cleo", "Love Actually"): 5, ("cleo", "Alien"): 1,
           ("dan", "Notting Hill"): 4, ("dan", "Matrix"): 2, ("eva", "Matrix"): 5, ("eva", "Blade Runner"): 4, ("eva", "Notting Hill"): 2}
users, items = (sorted({k[i] for k in ratings}) for i in (0, 1))
mean, K = sum(ratings.values()) / len(ratings), 1                          # one hidden property is enough here
P = {u: [random.gauss(0, 0.1) for _ in range(K)] for u in users}
Q = {i: [random.gauss(0, 0.1) for _ in range(K)] for i in items}
def predict(u, i): return mean + sum(p * q for p, q in zip(P[u], Q[i]))
for _ in range(2000):
    (u, i), r = random.choice(list(ratings.items()))
    e = r - predict(u, i)
    for k in range(K):
        p, q = P[u][k], Q[i][k]
        P[u][k] += 0.05 * (e * q - 0.1 * p); Q[i][k] += 0.05 * (e * p - 0.1 * q)

print(f"{'':<6}" + "".join(f"{i:>15}" for i in items))
for u in users: print(f"{u:<6}" + "".join(f"{predict(u, i):>13.1f}{'  ' if (u, i) in ratings else ' ?'}" for i in items))
```

```output
                Alien   Blade Runner  Love Actually         Matrix   Notting Hill
ada             5.5            4.9            1.3 ?          5.8 ?          1.3  
ben             4.6            4.2 ?          2.3            4.8            2.3 ?
cleo            2.1            2.5 ?          5.1            1.8 ?          5.1  
dan             2.5 ?          2.8 ?          4.5 ?          2.4            4.5  
eva             4.6 ?          4.3            2.2 ?          4.9            2.2
```

The fields with `?` were empty. Nobody told it about science fiction and romance.

Stars are rare. Clicks, viewing time and purchases (**implicit feedback**) are plentiful, but one-sided: *not* clicked can mean "don't like it" or "never saw it".

### How large ones do it

100 million items, 100 ms. So the work is done in a **funnel**:

```text
100,000,000 ──retrieval──→ 1000 ──ranking──→ 100 ──rules──→ 10
             (two towers,         (large model,     (variety, already
              nearest vectors)     many features)     seen, forbidden)
```

**Two towers**: one network makes a vector from the user, another from the item. The items' vectors are calculated in advance and stored in a vector index ([search](../databases/search.md)).

**Measuring**: precision@10, **NDCG** (what's right at the top counts more). But offline numbers only know what the *old* system showed. The A/B test decides.

### What it does to people

- **Feedback loop**: you train on what you've shown. Popular things get more popular. So always mix in something random.
- **What's optimised is what you get.** If you optimise clicks, you get clickbait. If you optimise viewing time, you get outrage. It is better to ask people afterwards whether it was worth it, and to count "saved" and "came back".
- Explain ("because you …"), and let people correct it.

## Graphs

Molecules, social networks, road maps, payment flows, knowledge graphs. A table or a grid doesn't fit: each node has a different number of neighbours, and their order has no meaning.

### Without a network: classical features

Degree, PageRank, number of common neighbours, triangles, communities (**Louvain**). As columns for gradient boosting, they're often enough. For fraud: "how many accounts share this device?" is worth more than most models.

**node2vec**: walk randomly through the graph, take the paths as "sentences", and use word2vec on them. Embeddings for nodes.

### Graph neural networks

There is one main idea: **message passing**. Every node collects its neighbours' vectors, combines them with its own, and passes them through a small network. After k rounds, it knows its surroundings up to distance k.

\\[ h_v' = g\Big( W_1 h_v + W_2 \\, \text{mean}\_{u \in N(v)} \\, h_u \Big) \\]

The aggregation (sum, mean, max) must not depend on the order. The weights are the same at every node: a convolution, only not on a grid. (The transformer is the special case in which everyone is connected to everyone.)

Even *without* learning, message passing shows what it can do. Two people in a club of 34 are known, and the rest is to be guessed from friendships (a famous data set by Zachary, 1977; the club really did split):

```python
friends = """1 2,1 3,1 4,1 5,1 6,1 7,1 8,1 9,1 11,1 12,1 13,1 14,1 18,1 20,1 22,1 32,2 3,2 4,2 8,2 14,2 18,2 20,2 22,2 31,3 4,3 8,3 9,3 10,
3 14,3 28,3 29,3 33,4 8,4 13,4 14,5 7,5 11,6 7,6 11,6 17,7 17,9 31,9 33,9 34,10 34,14 34,15 33,15 34,16 33,16 34,19 33,19 34,20 34,21 33,
21 34,23 33,23 34,24 26,24 28,24 30,24 33,24 34,25 26,25 28,25 32,26 32,27 30,27 34,28 34,29 32,29 34,30 33,30 34,31 33,31 34,32 33,32 34,33 34"""
near = {n: set() for n in range(1, 35)}
for pair in friends.replace("\n", "").split(","):
    a, b = map(int, pair.split()); near[a].add(b); near[b].add(a)
real = {1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 17, 18, 20, 22}                  # went with the trainer (1); the others with the boss (34)

h = {n: 0.0 for n in near} | {1: 1.0, 34: -1.0}
for step in range(1, 51):
    h = {n: sum(h[m] for m in near[n]) / len(near[n]) for n in near} | {1: 1.0, 34: -1.0}
    if step in (1, 2, 50):
        right = sum((h[n] > 0) == (n in real) for n in near if h[n] != 0)
        print(f"after {step:>2} rounds: {sum(v != 0 for v in h.values())} of 34 have an opinion, {right} right")
print("wrong:", [n for n in near if (h[n] > 0) != (n in real)], "| most torn:", min(near, key=lambda n: abs(h[n])))
```

```output
after  1 rounds: 27 of 34 have an opinion, 27 right
after  2 rounds: 34 of 34 have an opinion, 33 right
after 50 rounds: 34 of 34 have an opinion, 33 right
wrong: [9] | most torn: 3
```

Two labels, and the structure tells the rest.

**Tasks**: about nodes (is this account a fraudster?), edges (will these two connect? = *recommending*), or whole graphs (is this molecule poisonous?).

**Limits**: after many rounds, all nodes look the same (**over-smoothing**), so usually 2–4 layers. Bottlenecks squeeze information from many nodes into one vector. With billions of nodes, one samples the neighbours (**GraphSAGE**).

**Successes**: AlphaFold (relationships between amino acids), new antibiotics, arrival times in map services, weather forecasts (GraphCast) that beat simulations.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Collaborative filtering | From the behaviour of others |
| Cold start | Nothing known yet |
| Implicit feedback | Clicks rather than ratings |
| Matrix factorisation | Table as a product of two narrow ones |
| Retrieval, ranking | Choosing roughly; sorting precisely |
| Two-tower | One network each for user and item |
| NDCG, precision@k | Quality of a sorted list |
| Filter bubble | Only ever more of the same |
| GNN, message passing | Network on graphs; its basic step |
| Homophily | Neighbours resemble one another |
| Link prediction | Guessing missing edges |
| Over-smoothing | All nodes become the same |

## Exercises

1. A new film without any ratings: what does the first program say about it? How do you help it?
2. In the club, use only one round of message passing. Whom do you know nothing about?
3. Design "people you may know". Which features, and what should *never* be suggested?

<details><summary>Answers</summary>

1. Practically the mean: its vector is still random. Estimate a start vector from the content (genre, text), and show it to some people on purpose.
3. Common friends, weighted by rarity, same school or company. Never: from address books of others without consent, blocked people, patients of the same doctor, a sex worker's clients. All of these have really happened.

</details>

## Going deeper

- "Matrix Factorization Techniques for Recommender Systems", Koren, Bell and Volinsky.
- "Deep Neural Networks for YouTube Recommendations", Covington et al.
- "A Gentle Introduction to Graph Neural Networks" (distill.pub, interactive).
- Stanford's CS224W: lectures online.
