# Information theory

In 1948 Claude Shannon asked how much information a message contains, and found that it can be measured in bits, like length in metres. The answer sets hard limits for compression and communication, and supplies the error measure that trains today's AI models.

## Information is surprise

"The sun rose today" tells you nothing. "It snowed in the Sahara" tells you a lot. The less likely a message, the more information it carries:

\\[ I(x) = \log_2 \frac{1}{p(x)} = -\log_2 p(x) \\]

A fair coin flip gives 1 bit. One of 8 equally likely outcomes gives 3 bits. Something certain gives 0. The logarithm makes independent surprises add up, as they should: two coin flips give 2 bits.

A bit in this sense is one yes/no question that halves the possibilities.

## Entropy

The **entropy** of a source is its average surprise:

\\[ H = -\sum_x p(x) \log_2 p(x) \\]

- It is 0 if one outcome is certain.
- It is largest, \\( \log_2 n \\), when all n outcomes are equally likely.

A coin that shows heads 90% of the time has an entropy of 0.47 bits. You can predict it fairly well, so each flip tells you less than half a bit.

```c
#include <math.h>
#include <stdio.h>
#include <string.h>

double entropy(const char *s) {
    int count[256] = {0};
    double n = strlen(s), h = 0;
    for (const char *p = s; *p; p++) count[(unsigned char)*p]++;
    for (int i = 0; i < 256; i++)
        if (count[i]) h -= count[i] / n * log2(count[i] / n);
    return h;
}

int main(void) {
    const char *texts[] = {"aaaaaaaaaaaaaaaa", "abababababababab",
                           "the cat sat on the mat", "q8Zx!mP2vK#w9LrT"};
    for (int i = 0; i < 4; i++)
        printf("%.2f bits per character: %s\n", entropy(texts[i]), texts[i]);
}
```

```output
0.00 bits per character: aaaaaaaaaaaaaaaa
1.00 bits per character: abababababababab
3.01 bits per character: the cat sat on the mat
4.00 bits per character: q8Zx!mP2vK#w9LrT
```

This looks only at single letters. `ababab…` scores 1 bit, though after the first two letters nothing surprises you. True entropy depends on the best *prediction* possible, with all the context. For English, with enough context, it is around 1 bit per letter, although we store 8.

## The limit of compression

**Shannon's source coding theorem:** no lossless code can use fewer bits per symbol, on average, than the entropy. And you can get as close as you like.

The way to get there: give short codes to common symbols. **Huffman coding** does it with a tree. Put the two rarest symbols under one node, treat it as a symbol with their combined frequency, and repeat.

```text
 frequencies: a 50%, b 25%, c 12.5%, d 12.5%

        *
      0/ \1                a = 0
      a   *                b = 10
        0/ \1              c = 110
        b   *              d = 111
          0/ \1
          c   d       average: 1.75 bits, exactly the entropy
```

No code is the beginning of another (a **prefix code**), so you need no separators. ZIP, PNG and JPEG contain Huffman coding. Newer formats such as Zstandard use **ANS** (asymmetric numeral systems), which can spend fractions of a bit per symbol.

So all compression is prediction plus coding. If you can predict the next symbol better, you can compress better. A language model is, in a precise sense, a compressor.

Encrypted or already compressed data looks random. It has maximal entropy, and cannot be compressed again. So compress first, and encrypt afterwards. (But be careful: if an attacker can insert text next to a secret and watch the *length*, compression leaks it. That was the CRIME attack on TLS.)

## Noisy channels

Now add noise that flips bits. You protect a message with **redundancy**. The crude way is to say everything three times. Better:

- A **parity bit** makes the number of ones even. It detects one flipped bit but cannot find it.
- A **checksum** or **CRC** detects nearly all accidental errors. Ethernet and ZIP use CRC-32.
- An **error-correcting code** can repair errors. A **Hamming code** uses 3 parity bits for 4 data bits, each covering a different subset. The pattern of failed checks spells out the position of the error.
- **Reed–Solomon codes** treat data as a polynomial and store extra points of it. QR codes survive a coffee stain because of them, and storage systems use the same idea as **erasure coding**: split a file into 10 parts plus 4 extra, and any 10 of the 14 are enough. That costs 1.4 times the space, where three full copies cost 3 times.

**Hamming distance** is the number of positions in which two words differ. If all valid words are at least d apart, you can detect d − 1 errors and correct \\( \lfloor (d-1)/2 \rfloor \\).

**Shannon's channel capacity** gives the other hard limit. For a channel with bandwidth B and signal-to-noise ratio S/N:

\\[ C = B \log_2(1 + S/N) \quad \text{bits per second} \\]

Below C, some code makes errors as rare as you like. Above C, none does. Modern Wi-Fi and 5G come close to this limit. It tells you why "more bars" means faster (more signal), and why more bandwidth helps more than more power (it is outside of the logarithm).

## Cross-entropy: the loss of machine learning

Suppose that the truth has distribution p, and you build your code for a wrong guess q. You then pay on average

\\[ H(p, q) = -\sum_x p(x) \log q(x) \\]

bits. This is the **cross-entropy**. It is never less than the entropy of p, and the difference is the price of being wrong, the **KL divergence**:

\\[ D(p \parallel q) = \sum_x p(x) \log \frac{p(x)}{q(x)} \ge 0 \\]

A classifier or a language model outputs q, its guess, and the truth is one correct answer. The cross-entropy is then just \\( -\log q(\text{correct}) \\): how surprised the model was. Training makes the surprise small.

**Perplexity** is \\( 2^H \\) (or \\( e^H \\), with natural logarithms): "the model is as unsure as if it chose between this many equally likely words".

**Mutual information** is how many bits knowing X saves you about Y. Decision trees choose their questions by it, under the name **information gain**.

## Kolmogorov complexity

Another way to measure information: the length of the shortest program that prints a string. A million zeros have a short program. A million random bits have none shorter than themselves. This is the deepest definition of "random" that we have, and it has a catch: no program can compute it. The theory part shows why.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Entropy | Average surprise; the least number of bits needed |
| High-entropy | Looks random, like keys and compressed files |
| Lossless, lossy | Fully restorable, or not |
| Parity, checksum, CRC | Extra bits that reveal errors |
| ECC | Error-correcting code. ECC memory repairs single flipped bits |
| Erasure coding | Storage that survives lost parts without full copies |
| Cross-entropy, KL divergence | Costs of using the wrong probabilities |
| Perplexity | How many options the model is torn between |
| Channel capacity | The maximum reliable rate |

## Exercises

1. How many yes/no questions do you need to find one of a million items? What does each question have to do?
2. A log has 99% `INFO` and 1% `ERROR`. What is the least number of bits per entry for the level?
3. A secret scanner looks for strings with high entropy in source code. Why does that work, and what will it wrongly report?
4. A model gives the correct next word a probability of 0.25. What is its loss in bits? In nats (natural logarithm)?

<details><summary>Answers</summary>

1. 20, since \\( 2^{20} \\) is just over a million. Each question must split the remaining items in half.
2. \\( -0.99 \log_2 0.99 - 0.01 \log_2 0.01 \approx 0.081 \\) bits. That is why column stores compress logs so well.
3. Keys are random, so all characters are equally likely, unlike in words and code. It will also report hashes, UUIDs, and embedded images.
4. 2 bits, or about 1.39 nats.

</details>

## Going deeper

- *Information Theory, Inference, and Learning Algorithms*, David MacKay. Free, brilliant, full of puzzles.
- *A Mathematical Theory of Communication*, Shannon, 1948. Unusually readable for a founding paper.
