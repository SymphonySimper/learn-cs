# Sequences: from n-grams to attention

"The dog bit the man" and "The man bit the dog": the same words. In text, sound and time series, the *order* counts, and the length is not fixed. This chapter tells how three ideas each solved the problem of the one before, until the transformer remained.

## Counting: n-grams

How likely is a word after the previous ones? Count.

```python
import random
from collections import Counter, defaultdict
random.seed(3)

text = ("the cat sat on the mat . the dog sat on the rug . the cat saw the dog . the dog saw the cat on the mat . "
        "the bird sat on the cat . the dog ran to the bird . ").split()

def model(n):
    table = defaultdict(Counter)
    for i in range(len(text)): table[tuple(text[max(0, i - n):i])][text[i]] += 1
    return table

for n in (0, 1, 3):
    table, words = model(n), []
    while len(words) < 14:
        options = table.get(tuple(words[max(0, len(words) - n):]) if n else ())
        if not options: break
        words.append(random.choices(list(options), options.values())[0])
    print(f"{n} words of memory: {' '.join(words)}")
print("after 'the':", dict(model(1)[("the",)]))
```

```output
0 words of memory: the on cat mat . the the rug the the to on dog on
1 words of memory: the cat on the dog saw the cat . the cat sat on the
3 words of memory: the cat sat on the cat . the dog sat on the cat .
after 'the': {'cat': 4, 'mat': 2, 'dog': 4, 'rug': 1, 'bird': 2}
```

With more memory, the text gets better. But: with 50,000 words there are \\( 50000^3 \\) triples, and you will never have seen most of them. The table knows nothing about "cat" and "dog" being similar.

## Neural instead of counting

Bengio (2003): give each word a vector (embedding), and let a network calculate the next one from the last n. Similar words have similar vectors, so what has been learned about cats carries over to dogs. But the window is still fixed.

## Recurrent networks (RNN)

Read word by word, and carry a **state** along:

\\[ h_t = \tanh(W h_{t-1} + U x_t) \\]

The same weights at each step, any length. Unrolled, it is a deep network with one layer for each word, and has its problem in the extreme: after 50 words, the gradient has vanished. It forgets the beginning.

**LSTM** (1997) and **GRU**: a memory with **gates**. Learned switches decide: forget? write? read? If the gate is open, information (and gradient) passes unchanged, the same idea as residual connections. Until 2017, that was the state of the art, for translation, speech recognition and handwriting.

Two weaknesses remain. The entire content of a sentence must go through *one* vector. And you have to calculate one step after another, which a GPU finds unbearable.

## Attention

2014, for translation (Bahdanau): why compress the whole sentence into one vector? Let the decoder look back at *all* input words at each step, and weight them: which one matters now?

It is a soft lookup in a table:

- **Query**: what this word is looking for.
- **Key**: what do I offer?
- **Value**: what do I pass on?

```python
import math
def softmax(v): m = max(v); e = [math.exp(x - m) for x in v]; return [x / sum(e) for x in e]
def attend(query, keys, values):
    scores = [sum(q * k for q, k in zip(query, key)) / len(query) ** 0.5 for key in keys]
    weights = softmax(scores)
    return weights, [sum(w * v[i] for w, v in zip(weights, values)) for i in range(len(values[0]))]

# "The animal didn't cross the street because it was too tired."
# Vectors by hand: (is a living thing, is a place, is a noun). In reality they are learned.
words = {"animal": [2, 0, 1], "street": [0, 2, 1], "cross": [0, 1, 0], "tired": [1, 0, 0]}
for meaning, query in {"it was too tired": [2, 0, 1], "it was too wide": [0, 2, 1]}.items():
    weights, _ = attend(query, list(words.values()), list(words.values()))
    print(f"{meaning:<17}", {w: round(p, 2) for w, p in zip(words, weights)})
```

```output
it was too tired  {'animal': 0.75, 'street': 0.07, 'cross': 0.04, 'tired': 0.13}
it was too wide   {'animal': 0.07, 'street': 0.75, 'cross': 0.13, 'tired': 0.04}
```

Every word is reached in *one* step, no matter how far away it is.

## Attention Is All You Need

2017 (Vaswani et al.): then leave out the recurrence entirely. Only attention, plus small networks in between, stacked. All words at the same time, in parallel. The **transformer** was better *and* faster to train, and therefore it was possible to make it larger and larger. Everything else about it is in the next part.

The price: every word looks at every word, \\( O(n^2) \\).

## Is there anything else?

**State space models** (Mamba): recurrent again, but formulated such that training is parallel. The cost is linear in the length. Often mixed with attention in newer models.

## Time series

Examples are sales, electricity and temperature. Look at **trend**, **season** and remainder. Begin with the baseline "the same as a week ago". It is hard to beat. Then try exponential smoothing, ARIMA, or gradient boosting with features such as day of the week and yesterday's value. Use neural networks only with a great many series. And always test on the *future*.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Token | Unit of a sequence |
| Language model | Probabilities for what comes next |
| Hidden state | Memory of an RNN |
| Gate | Learned switch between 0 and 1 |
| Encoder–decoder, seq2seq | Read, then write |
| Query, key, value | Search; label; content |
| Self-attention | A sequence looks at itself |
| Teacher forcing | Feeding in the right previous word in training |
| Perplexity | \\( e^{\text{loss}} \\): among how many words is it wavering |
| Autoregressive | Based on its own previous outputs |

## Exercises

1. The 3-word model copies its source nearly word for word. Which concept from the first chapter is this?
2. Why divide by \\( \sqrt d \\)?
3. What is the perplexity of a model that guesses evenly among 1000 words?

<details><summary>Answers</summary>

1. Overfitting: too many possibilities for too little data.
2. With long vectors the dot products get large, softmax becomes almost 0/1, and the gradient vanishes.
3. 1000.

</details>

## Going deeper

- "Understanding LSTM Networks", Christopher Olah.
- "The Unreasonable Effectiveness of Recurrent Neural Networks", Andrej Karpathy.
- "Visualizing A Neural Machine Translation Model", Jay Alammar.
- *Speech and Language Processing*, Jurafsky and Martin. Free online.
