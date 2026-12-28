# Tokens and embeddings

A **language model** does exactly one thing: it reads a piece of text and gives a probability for each possible continuation. Everything it seems to be able to do, translating, programming, explaining, comes from doing this one thing very well. This part shows how.

First question: what is "a piece of text" to a computer?

## Why not words or letters?

- **Words**: there are infinitely many ("unforgettableness", typing errors, names). An unknown word would be a hole.
- **Letters/bytes**: only 256 of them, but texts become very long, and long is expensive.

The compromise: **tokens**, frequent pieces of text. "the" is one, "tokenisation" perhaps `token` + `isation`. Rule of thumb for English: 1 token ≈ 4 characters ≈ ¾ of a word.

## Byte pair encoding

Start with single bytes. Look for the most frequent neighbouring pair, and make it a new token. Repeat, 100,000 times. (It is a compression algorithm from 1994.)

```python
from collections import Counter

text = "low lower lowest slow slower slowest new newer newest show shower wide wider widest " * 3
tokens = [chr(b) for b in text.encode()]
rules = []
for _ in range(12):
    pair, count = Counter(zip(tokens, tokens[1:])).most_common(1)[0]
    if count < 2: break
    rules.append(pair)
    out, i = [], 0
    while i < len(tokens):
        if tuple(tokens[i:i + 2]) == pair: out.append(tokens[i] + tokens[i + 1]); i += 2
        else: out.append(tokens[i]); i += 1
    tokens = out
print(len(text), "characters ->", len(tokens), "tokens")
print("learned:", [a + b for a, b in rules])

def encode(word):
    parts = list(word)
    for a, b in rules:                                    # apply the rules in the order they were learned
        i = 0
        while i < len(parts) - 1:
            if (parts[i], parts[i + 1]) == (a, b): parts[i:i + 2] = [a + b]
            else: i += 1
    return parts
for word in ["slowest ", "glowest ", "xyz"]: print(repr(word), "->", encode(word))
```

```output
252 characters -> 99 tokens
learned: ['ow', 'low', 'er', 'er ', 'es', 'est', 'est ', 'slow', 'ne', 'new', 'wi', 'wid']
'slowest ' -> ['slow', 'est ']
'glowest ' -> ['g', 'low', 'est ']
'xyz' -> ['x', 'y', 'z']
```

Nobody told it that "-est" is an ending. And never-seen words break down into known parts, in the worst case into bytes.

## What follows from it

Many oddities of language models are oddities of the tokens:

- **Counting letters** ("How many r's in strawberry?"): the model sees two or three numbers, and no letters.
- **Arithmetic**: 1234567 may be divided into `123`, `456`, `7`. Carrying over becomes awkward.
- **Other languages** need more tokens for the same content, since the tokeniser was trained mainly on English. So they cost more and fill the context sooner.
- **Spaces** belong to the token: `" hello"` ≠ `"hello"`.
- **Code**: indentation is a real cost factor; good tokenisers have tokens for 4, 8, 12 spaces.

**Special tokens** separate the roles: `<|user|>`, `<|assistant|>`, `<|end|>`. Ordinary text must *not* be able to generate them, or else a user could forge a system message.

## From number to meaning

Token 4821 is only a number in a list. The first layer is a table: 100,000 rows, each a vector of several thousand numbers, the **embedding**. It is learned like all the other weights.

Similar tokens get similar vectors, since they occur in similar surroundings. Directions have meanings: singular–plural, male–female, country–capital. With thousands of dimensions there's room for very many nearly independent directions.

## Embeddings of whole texts

Special models turn a sentence or a document into *one* vector, trained so that texts with a similar *meaning* lie close together. "How do I reset my password?" finds "Forgotten your login details?", without a common word. That is the basis of semantic search (vector databases, in the databases part) and of RAG, which comes later.

To be observed: only compare vectors from the *same* model. And the similarity is one of topic: "I love it" and "I don't love it" lie close together.

## Position

A transformer looks at all tokens at the same time and so doesn't know the order by itself. So information about the place must be mixed in:

- *added*: one vector for each position (the original way).
- **RoPE**: rotate query and key by an angle that depends on the position. In the dot product, only the *difference* of the angles remains, i.e. the distance. The standard today, and it can be stretched to longer texts.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Token, vocabulary | Piece of text; all of them |
| BPE, SentencePiece | Method; tool |
| Special token | Control sign, not text |
| Embedding | Vector for a token or a text |
| Context window | How many tokens fit in at most |
| Positional encoding, RoPE | Information about the place; by rotation |
| Chat template | Pattern for putting messages into tokens |
| Semantic search | Search by meaning |

## Exercises

1. Train the program on your own source code. Which tokens arise?
2. Estimate the number of tokens in this chapter. Check it with an online tokeniser.
3. Why does the vocabulary not simply have a million entries?

<details><summary>Answers</summary>

3. The table and the output layer grow with it, rare tokens hardly get trained, and the gain in length becomes smaller and smaller.

</details>

## Going deeper

- "Let's build the GPT Tokenizer", Andrej Karpathy (video).
- "The Illustrated Word2vec", Jay Alammar.
- *Speech and Language Processing*, Jurafsky and Martin, chapters 2 and 5 or so. Free online.
