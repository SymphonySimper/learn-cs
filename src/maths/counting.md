# Counting and combinatorics

"How many are there?" decides whether brute force is possible, how long a password must be, and how likely a collision is. **Combinatorics** is the craft of counting without listing.

## Two rules

- **Product rule.** If you make independent choices one after another, multiply. A 4-digit PIN has 10 × 10 × 10 × 10 = 10,000 possibilities.
- **Sum rule.** If you choose from separate groups, add. A code that is either a 4-digit PIN or a 6-digit PIN: 10,000 + 1,000,000.

If the groups overlap, you counted the overlap twice, so take it away again: \\( \lvert A \cup B \rvert = \lvert A \rvert + \lvert B \rvert - \lvert A \cap B \rvert \\). This is **inclusion–exclusion**.

The product rule explains why each extra character of a password helps so much. A password of length L from an alphabet of size k has \\( k^L \\) possibilities. Its strength in bits is \\( L \log_2 k \\), provided that it was chosen at random. Humans do not choose at random, so the formula is an upper limit.

| Password | Possibilities | Bits |
|---|---|---|
| 8 random lower-case letters | 26⁸ ≈ 2 × 10¹¹ | 38 |
| 8 random printable characters | 94⁸ ≈ 6 × 10¹⁵ | 52 |
| 16 random lower-case letters | 26¹⁶ ≈ 4 × 10²² | 75 |
| 6 random words from a list of 7776 | 7776⁶ ≈ 2 × 10²³ | 78 |

Length beats strange characters.

## Order matters: permutations

In how many orders can n different things be arranged? There are n choices for the first, n − 1 for the second, and so on: \\( n! \\).

Factorials grow faster than exponentials. 10! is 3.6 million. 20! is 2.4 × 10¹⁸. A delivery route with 20 stops cannot be solved by trying all orders.

If you arrange only k out of n: \\( \frac{n!}{(n-k)!} \\).

## Order does not matter: combinations

To choose k items out of n when the order is irrelevant, take the arrangements and divide by the \\( k! \\) orders of each selection:

\\[ \binom{n}{k} = \frac{n!}{k!(n-k)!} \\]

Read it as "n choose k". The most useful case is pairs: \\( \binom{n}{2} = \frac{n(n-1)}{2} \\). It is the number of handshakes among n people, of connections if n services all talk to each other, and of communication paths in a team. Ten people have 45, and fifty have 1225. That quadratic growth is why large teams need structure.

**Pascal's rule** computes the same number without big factorials: \\( \binom{n}{k} = \binom{n-1}{k-1} + \binom{n-1}{k} \\). Look at one particular item. Either it is in the selection (choose k − 1 from the rest), or it is not (choose k from the rest). This way of thinking, "look at one item and split into cases", is the heart of dynamic programming.

```c
#include <stdio.h>

int main(void) {
    long row[8] = {1};
    for (int n = 0; n < 8; n++) {
        for (int k = 0; k <= n; k++) printf("%ld ", row[k]);
        printf("\n");
        for (int k = 7; k > 0; k--) row[k] += row[k - 1];
    }
}
```

```output
1 
1 1 
1 2 1 
1 3 3 1 
1 4 6 4 1 
1 5 10 10 5 1 
1 6 15 20 15 6 1 
1 7 21 35 35 21 7 1
```

Each row sums to a power of two, because it counts all subsets of n items by their size, and there are \\( 2^n \\).

## Subsets, sequences and explosions

| Problem | Count | Largest n that brute force can manage |
|---|---|---|
| Pairs | about n²/2 | 100,000 |
| Triples | about n³/6 | 1,000 |
| Subsets | 2ⁿ | 25 to 30 |
| Orderings | n! | 11 or 12 |

If you estimate about a billion simple steps per second, this table tells you at a glance whether an idea can work. The growth of the last two is what people mean by **combinatorial explosion**.

## Stars and bars

In how many ways can you hand 10 identical requests to 3 servers? Write the requests as stars and put 2 bars between them: `***|*****|**`. Each arrangement of 10 stars and 2 bars is one way, so \\( \binom{12}{2} = 66 \\).

## The birthday problem

How many people must be in a room for a 50% chance that two share a birthday? Most people guess about 180. The answer is 23, because what counts is the number of *pairs*: 23 people form 253.

Compute the chance that everybody is different:

\\[ \frac{365}{365} \cdot \frac{364}{365} \cdot \frac{363}{365} \cdots \\]

A handy rule: among N equally likely values, expect the first collision after about \\( 1.2\sqrt{N} \\) draws.

```c
#include <stdio.h>
#include <math.h>

int main(void) {
    double all_different = 1;
    int people = 0;
    while (all_different > 0.5) {
        all_different *= (365.0 - people) / 365.0;
        people++;
    }
    printf("birthdays: %d people\n", people);

    int bits[] = {32, 64, 122, 128, 256};
    for (int i = 0; i < 5; i++)
        printf("%3d-bit values: collision after about 10^%.1f\n",
               bits[i], log10(1.177) + bits[i] / 2.0 * log10(2));
}
```

```output
birthdays: 23 people
 32-bit values: collision after about 10^4.9
 64-bit values: collision after about 10^9.7
122-bit values: collision after about 10^18.4
128-bit values: collision after about 10^19.3
256-bit values: collision after about 10^38.6
```

This has serious consequences:

- 32-bit random IDs start to collide after about 77,000 of them.
- A hash of n bits gives only n/2 bits of protection against someone looking for *any* collision. For 128-bit security you need a 256-bit hash. This is the **birthday attack**.
- Random UUIDs have 122 random bits, so you need around 10¹⁸ of them. For most systems they are unique for all practical purposes.

## Recurrences

Often you can count something through smaller versions of itself. In how many ways can you climb n steps, if you take one or two at a time? The last move was a single step or a double one, so

\\[ W(n) = W(n-1) + W(n-2) \\]

This is a **recurrence**, and this one gives the Fibonacci numbers. Recurrences also describe the running time of recursive programs. Merge sort splits the work in two halves and then merges: \\( T(n) = 2T(n/2) + n \\). We will solve that one in the algorithms part.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Permutation | An arrangement in order |
| Combination | A selection without order |
| Combinatorial explosion | The number of cases grows so fast that trying all is hopeless |
| Brute force | Trying every possibility |
| Search space | The set of all candidates |
| Birthday bound | Collisions appear after about the square root of the number of values |
| Keyspace | The number of possible keys |

## Exercises

1. A test matrix has 4 operating systems, 5 browsers and 3 screen sizes. How many runs? What if you add 2 languages?
2. In how many ways can you pick 3 reviewers from 12 people?
3. A URL shortener uses 7 characters from a–z, A–Z and 0–9. How many URLs can it hold? If it picks codes at random without checking, when does the first collision become likely?
4. How many different bytes have exactly 4 bits set?

<details><summary>Answers</summary>

1. 60, then 120. Every new dimension multiplies. This is why teams test only selected combinations.
2. \\( \binom{12}{3} = \frac{12 \cdot 11 \cdot 10}{6} = 220 \\).
3. \\( 62^7 \approx 3.5 \times 10^{12} \\). The square root is about 1.9 million, so after roughly 2.2 million URLs. Always check for a collision, or use a counter.
4. \\( \binom{8}{4} = 70 \\).

</details>

## Going deeper

- *Concrete Mathematics*, Graham, Knuth and Patashnik. Harder, funny, and excellent.
- *Mathematics for Computer Science*, the part on counting.
