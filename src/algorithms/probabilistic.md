# Probabilistic data structures

If you accept an answer that is slightly wrong, with a known probability, you can often do with a thousandth of the memory. Big systems use these structures everywhere, and people who do not know them wonder how it is possible.

## Bloom filter: "have I seen this?"

A **Bloom filter** is an array of m bits and k hash functions. To add a key, set the k bits at its hash positions. To check a key, look at its k bits:

- if any is 0: **definitely not** in the set;
- if all are 1: **probably** in the set. (Others may have set those bits.)

So there are **false positives**, but never false negatives.

```c
#include <stdint.h>
#include <stdio.h>

enum { M = 100000, K = 7, N = 10000 };      /* 10 bits per key */
static uint8_t bits[M / 8 + 1];

uint64_t mix(uint64_t x) {
    x ^= x >> 33; x *= 0xff51afd7ed558ccd;
    x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53;
    return x ^ x >> 33;
}

/* Two hashes are enough to derive all k positions. */
uint64_t pos(uint64_t key, int i) { return (mix(key) + i * (mix(key ^ 0x5bd1) | 1)) % M; }

void add(uint64_t key) {
    for (int i = 0; i < K; i++) bits[pos(key, i) / 8] |= 1 << pos(key, i) % 8;
}
int maybe(uint64_t key) {
    for (int i = 0; i < K; i++)
        if (!(bits[pos(key, i) / 8] >> pos(key, i) % 8 & 1)) return 0;
    return 1;
}

int main(void) {
    for (uint64_t k = 0; k < N; k++) add(k);
    int missed = 0, wrong = 0;
    for (uint64_t k = 0; k < N; k++) missed += !maybe(k);
    for (uint64_t k = N; k < 11 * N; k++) wrong += maybe(k);
    printf("%d keys in %d KB\n", N, M / 8 / 1000);
    printf("missed %d, false positives %.2f%%\n", missed, 100.0 * wrong / (10 * N));
}
```

```output
10000 keys in 12 KB
missed 0, false positives 0.85%
```

**10 bits per key give about 1% false positives**, whatever the size of the keys. The best k is \\( 0.7 \cdot m/n \\).

Use it as a cheap doorkeeper in front of something expensive:

- LSM databases ask it before reading a file on disk: "is the key in here at all?"
- Browsers have checked addresses against lists of malicious sites this way.
- A cache stores an object only when it is requested for the second time.

You cannot delete from it, or count. **Cuckoo filters** and **xor filters** are newer variants, smaller or with deletion.

## HyperLogLog: "how many different ones?"

Counting the distinct visitors of a website exactly needs memory for each of them. **HyperLogLog** estimates billions within 1–2%, in 12 KB.

The idea: hash each item and look at the zeros at the front. Half of all hashes begin with 1, a quarter with 01, an eighth with 001. If the longest run of leading zeros you have seen is 20, you have probably seen about \\( 2^{20} \\) different items. Repeated items give the same hash and change nothing.

One such number is very noisy. So split the hashes into 16,384 groups by their first bits, keep the maximum of each, and combine them with a harmonic mean.

And it can be **merged**: take the maximum per group, and you get the sketch of the union. Count per day, and later ask for any month. Redis has it as `PFCOUNT`, and data warehouses as `APPROX_COUNT_DISTINCT`.

## Count–min sketch: "how often?"

A table with d rows of w counters. Each row has its own hash function. To add: increase one counter per row. To ask: take the *minimum* of the d counters. Collisions can only make counts too large, never too small.

It finds the **heavy hitters** in a stream: the most frequent search terms, the address that floods you. Together with a heap of candidates, you get "trending topics".

## Quantiles

You want the p99 of a billion response times without storing them, and it should be mergeable across servers. **t-digest** and **DDSketch** keep many small buckets near the ends and coarse ones in the middle. HDR histograms use buckets whose width grows with the value.

## Sampling

**Reservoir sampling**: choose k random items from a stream of unknown length. Keep the first k. For item number i > k, keep it with probability k/i, in place of a random one of the chosen. At each moment, every item seen so far has the same chance of being in the sample.

## Similar sets

The **Jaccard similarity** of two sets is |A ∩ B| / |A ∪ B|. **MinHash**: hash all items of a set and keep the smallest hash. The probability that two sets have the *same* smallest hash is exactly their similarity. With 200 different hash functions, you compare documents by 200 numbers instead of by their contents.

**Locality-sensitive hashing** (LSH) makes similar things fall into the same bucket, on purpose. So near-duplicates among billions of pages are found without comparing all pairs. Similar ideas are behind vector search.

## Randomness as a design tool

- **Las Vegas** algorithms are always right, and their time is random: quicksort with random pivots.
- **Monte Carlo** algorithms have a fixed time, and are right with high probability: Bloom filters, the Miller–Rabin prime test.

If each run is wrong with probability ½ at most, 50 runs are all wrong with probability \\( 2^{-50} \\), which is less than the probability of a hardware fault.

**The power of two choices**: assign each request to a random server, and the fullest gets clearly more than average. Look at *two* random servers and take the emptier one, and the imbalance nearly vanishes: from about log n / log log n to log log n. One extra look, an exponential improvement. Load balancers use it.

## Jargon you can now read

| Term | Meaning |
|---|---|
| False positive / negative | Wrongly yes / wrongly no |
| Sketch | A small summary of a large stream |
| Cardinality estimation | Counting distinct items approximately |
| Heavy hitters | The most frequent items |
| Reservoir sampling | A fair sample from a stream |
| LSH | Similar items get equal hashes |
| P2C | The power of two choices |
| Mergeable | Summaries of parts give a summary of the whole |

## Exercises

1. A service has 100 million used names. How much memory does a Bloom filter with 1% error need? What do you do when it says "probably taken"?
2. Why does the filter never miss a key that was added?
3. You have the number of distinct visitors for each of 7 days. Why can you not compute that of the week, and why could you with HyperLogLog?
4. Write reservoir sampling for k = 1, and prove for 3 items that it is fair.

<details><summary>Answers</summary>

1. 1 billion bits, 125 MB. Then ask the database. For 99% of the free names you save that query.
2. Bits are only ever set, never cleared.
3. The same people come on several days, and the counts do not say how many. The sketches can be merged.
4. Keep item 1. Item 2 replaces it with probability ½, and item 3 replaces with ⅓. Item 3: ⅓. Item 2: ½ · ⅔ = ⅓. Item 1: ½ · ⅔ = ⅓.

</details>

## Going deeper

- *Probability and Computing*, Mitzenmacher and Upfal.
- "HyperLogLog in Practice", Google (paper).
- *Probabilistic Data Structures and Algorithms for Big Data Applications*, Andrii Gakhov.
