# The transformer in detail

The next chapter builds one. Here is the plan, with every part and the reason why it is there.

## The whole in one picture

```text
tokens ─→ embedding ─┐
                     ↓
     ┌──────── block, 30–100 times ────────┐
     │  x = x + attention(norm(x))          │   tokens talk to each other
     │  x = x + feed_forward(norm(x))       │   each thinks by itself
     └──────────────────────────────────────┘
                     ↓
             norm → linear → softmax → a probability for each token
```

Think of \\( x \\) as a main road (**residual stream**): a vector for each token that runs through all the layers. Each block *reads* from it and *adds* something. At the beginning it says "this token is 'bank'", and later "'bank' as in river, subject of the sentence, preceded by a negation".

## Attention

For each token three vectors, by multiplying with three learned matrices: query \\( Q \\) (what am I looking for?), key \\( K \\) (what do I offer?), value \\( V \\) (what do I tell?).

\\[ \text{Attention}(Q, K, V) = \text{softmax}\left(\frac{Q K^T}{\sqrt{d}}\right) V \\]

\\( QK^T \\) is a table of n × n: how well does each query match each key? Softmax makes shares out of it, and each token takes the correspondingly weighted mean of the values.

**Causal mask**: a token may only look *back*. Otherwise, in training, it would simply read off the answer. So all the entries to the right of the diagonal are set to −∞ before the softmax.

```python
import math
def softmax(v): e = [math.exp(x) for x in v]; return [x / sum(e) for x in e]

tokens = ["the", "cat", "that", "I", "saw", "sleeps"]
# Made-up vectors (animal?, verb?, function word?), so that something can be seen
Q = [[0, 0, 1], [1, 0, 0], [2, 0, 0], [0, 0, 1], [2, 0, 0], [3, 0, 0]]
K = [[0, 0, 1], [2, 0, 0], [0, 0, 1], [1, 0, 0], [0, 2, 0], [0, 2, 0]]
print(" " * 8 + "".join(f"{t:>8}" for t in tokens))
for i, t in enumerate(tokens):
    scores = [sum(a * b for a, b in zip(Q[i], K[j])) / 3 ** 0.5 if j <= i else -math.inf for j in range(len(tokens))]
    print(f"{t:>8}" + "".join(f"{w:8.2f}" if w else "       ." for w in softmax(scores)))
```

```output
             the     cat    that       I     saw  sleeps
     the    1.00       .       .       .       .       .
     cat    0.24    0.76       .       .       .       .
    that    0.08    0.83    0.08       .       .       .
       I    0.32    0.18    0.32    0.18       .       .
     saw    0.06    0.62    0.06    0.20    0.06       .
  sleeps    0.02    0.77    0.02    0.14    0.02    0.02
```

"sleeps" looks for its subject and finds "cat", past the words in between.

**Several heads**: instead of one large attention, 8–100 small ones side by side, each with its own matrices. One looks at the previous word, another for the subject, another for the opening bracket. Nobody assigns these jobs: they emerge. **Induction heads**: "have I seen this before? What came after it then?" That's a building block of the ability to learn from examples in the prompt.

## Feed-forward

An ordinary network of two layers for each token separately: go to four times the width, bend, back. Two thirds of the weights are here. It's thought that much of the factual knowledge sits in this place.

**Mixture of experts** (MoE): instead of one such network, for example 64, of which a small **router** chooses 2–8 for each token. So the model knows much, but needs little computation per token. Many of today's large models are built this way.

## The small parts

- **Norm** (RMSNorm) *before* each part: keeps the values stable.
- **Residual connections**: the motorway for the gradient.
- **Activation**: GELU or SwiGLU is used.
- **RoPE** gives the position.

## Three families

- **Decoder only** (GPT and nearly all of today's language models): writes on, looks only back.
- **Encoder only** (BERT): looks in both directions, doesn't write. For classification, search, embeddings. Small and quick, and often the better choice there.
- **Encoder–decoder** (T5, translation): reads one, writes the other.

## Cost

Each token with each: doubling the length gives four times the attention. Moreover, for each token keys and values have to be kept in memory. Remedies:

- **Grouped-query attention**: several heads share keys and values. This needs less memory.
- **Sliding window, sparse attention**: not all look at all.
- **FlashAttention**: mathematically the same, but arranged in a way that suits the memory hierarchy.

Counting weights, for a width of 4096, 32 layers and a vocabulary of 100,000: embedding 0.4 billion; per layer attention 4 × 4096² = 67 million and feed-forward 8 × 4096² = 134 million; in total about 7 billion.

## What is going on inside?

**Interpretability** tries to read it. Difficulty: a neuron doesn't stand for *one* concept, since there are more concepts than neurons, so they are superimposed (**superposition**). **Sparse autoencoders** pull them apart, and one finds directions for "Golden Gate Bridge", "error in the code", "flattery", which can also be turned up or down.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Residual stream | Vector per token through all layers |
| Head | One of several parallel attentions |
| Causal mask | No looking into the future |
| Self-attention, cross-attention | To the same sequence; to another |
| MLP, FFN | The part for each token on its own |
| MoE, router, active parameters | Experts; selection; those used per token |
| d_model, n_layers, n_heads | Width, depth, heads |
| MHA, GQA, MQA | Ways of sharing keys and values |
| Logits | Scores before the softmax |

## Exercises

1. Why must there be a non-linearity in the feed-forward part, when softmax is already non-linear?
2. What would happen without information about position?
3. Calculate the number of weights for width 768, 12 layers, vocabulary 50,000. Which well-known model is it?

<details><summary>Answers</summary>

1. The attention *mixes* values linearly (the weights are non-linear in x, but nothing new is calculated from an individual value). Without a bend, two matrices would collapse into one.
2. For the last token, "dog bites man" and "man bites dog" would look the same, up to the token itself: a bag of words.
3. 38 M + 12 × 12 × 768² = 38 M + 85 M ≈ 124 million: GPT-2 small.

</details>

## Going deeper

- "The Illustrated Transformer", Jay Alammar.
- 3Blue1Brown's series on deep learning, chapters 5–7.
- "Attention Is All You Need". After this chapter you can read it.
- "A Mathematical Framework for Transformer Circuits", Anthropic.
