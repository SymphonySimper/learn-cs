# Pretraining and scaling

How does a table of random numbers become a model that can explain quantum mechanics? By guessing the next token, several trillion times.

## Why guessing teaches so much

To predict the next word *really well*, you have to understand more and more:

- "The capital of France is …": facts.
- "3 × 17 = …": arithmetic.
- "He put the glass on the edge. The cat jumped onto the table. The glass …": physics and cats.
- "… and so the murderer was …", at the end of a crime novel: the entire plot.

Nobody ordered these abilities. They're worthwhile because they lower the loss. And no one has to label data: the text itself is the answer (**self-supervised**).

## The data

Trillions of tokens: web pages (Common Crawl), books, code, scientific papers, Wikipedia. The real work is cleaning:

1. Extract text from HTML.
2. **Remove duplicates**, including near ones (MinHash). Repeated text is learned by heart.
3. **Filter for quality**: rules, and small models that judge "is this like a good textbook?".
4. Remove personal data and harmful things.
5. Remove **test questions**, otherwise the evaluation lies (**contamination**).
6. Mix: more code, more mathematics than would occur naturally.

Data quality is one of the largest differences between models, and the one that labs talk about least. Increasingly there's **synthetic** data too: written by models, checked, selected.

## Scaling laws

The surprising finding (Kaplan 2020, Hoffmann 2022): the loss falls *predictably* with size, data and computation, as a power law over many orders of magnitude.

```python
def loss(params, tokens):                             # the "Chinchilla" law, constants refitted by Besiroglu et al. 2024
    return 1.8172 + 482.01 / params ** 0.3478 + 2085.43 / tokens ** 0.3658

print("compute     best size   tokens   tokens per weight   loss")
for exponent in (21, 22, 23, 24, 25):
    compute = 10 ** exponent                          # number of calculations = 6 * weights * tokens
    sizes = [10 ** (8 + i / 200) for i in range(1000)]
    best = min(sizes, key=lambda n: loss(n, compute / (6 * n)))
    tokens = compute / (6 * best)
    print(f"10^{exponent} {best / 1e9:9.1f} B {tokens / 1e9:9.0f} B {tokens / best:13.0f} {loss(best, tokens):13.2f}")
```

```output
compute     best size   tokens   tokens per weight   loss
10^21       2.8 B        60 B            21          2.31
10^22       9.0 B       185 B            21          2.14
10^23      29.5 B       565 B            19          2.03
10^24      95.5 B      1745 B            18          1.96
10^25     312.6 B      5331 B            17          1.91
```

(The constants printed in the original paper contained an error: they do not give the ratio of 20 that the paper itself recommends. A later replication corrected them. Checking published numbers pays off.)

Two lessons. For a given budget there's an *optimal* size (about 20 tokens per weight; earlier models were too large and trained too little). And: ten times the money buys an ever smaller, but *predictable*, piece. That's why companies were ready to spend so much: they could calculate the result beforehand.

In practice, one trains smaller models on *more* data than is optimal here, since later they are used billions of times, and small is cheap then.

**Emergent abilities**: some seem to appear suddenly from a certain size on. Partly this is due to the measure: "all 5 digits right" jumps even if each digit improves smoothly.

## The computation

A training run at the frontier: tens of thousands of GPUs, months, tens to hundreds of millions of dollars.

- **Distribute** in all ways at the same time (see ML in production): batch, matrices, layers.
- **Mixed precision**: bf16, partly 8 bits.
- **Failures** are normal. Regular checkpoints, automatic restart.
- The **network** between the GPUs is as important as they are.
- **Loss curve** watched day and night. Peaks? Go back to the last checkpoint.

You cannot try things out at full size. So everything is tested in small, and extrapolated.

## What comes out

What you have now is a **base model**. It *continues* text, and doesn't answer questions. "What is the capital of France?" may be followed by "What is the capital of Germany?", since it looks like a quiz sheet. It can do a great deal, but you have to phrase the question as the beginning of a text whose continuation is the answer. The next chapter makes an assistant out of it.

**In-context learning**: give it three examples in the prompt, and it does the fourth. No weight changes while it does this. That was the surprise about GPT-3.

## The other sort of scaling

Since about 2024: instead of a larger model, let it *think longer* when answering. There is more about this in the next chapter.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Pretraining | Guessing the next token on a gigantic amount of text |
| Base model | Result of it, not an assistant yet |
| Scaling law | Loss as a power law of the effort |
| Chinchilla-optimal | Best ratio of size to data |
| FLOP, FLOP/s | One calculation; calculations per second |
| Contamination | Test questions in the training data |
| Few-shot, zero-shot | With, without examples in the prompt |
| Emergent | Not visible in small models |
| Open weights | Weights to download (≠ open source: data and code are often missing) |
| Knowledge cutoff | Until when the training data reach |

## Exercises

1. A run needs 10²⁴ calculations. How long do 1000 GPUs take, with 10¹⁵ per second each at 40% utilisation?
2. Why does the first term in the formula, 1.82, never disappear?
3. Give a base model a prompt that makes it translate.

<details><summary>Answers</summary>

1. 10²⁴ / (1000 × 10¹⁵ × 0.4) = 2.5 million seconds ≈ 29 days.
2. It is the entropy of the text itself: how the sentence continues is really open.
3. "English: Good morning. / French: Bonjour. / English: Where is the station? / French:"

</details>

## Going deeper

- "Training Compute-Optimal Large Language Models", Hoffmann et al.
- "The Llama 3 Herd of Models" (Meta): unusually open about the details.
- "The Ultra-Scale Playbook" (Hugging Face): distributed training, explained thoroughly.
- "The Bitter Lesson", Richard Sutton: one page.
