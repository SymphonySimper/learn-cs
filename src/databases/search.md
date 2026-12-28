# Search engines and information retrieval

`WHERE text LIKE '%rust book%'` reads everything, finds only this exact sequence, and does not know which hit is the best. A search engine answers in milliseconds, understands "books about Rust", and puts the best first. This chapter builds one.

## The inverted index

Instead of "document → words", store **"word → documents"**. Just like the index at the end of a book.

```text
rust   -> 1, 4, 9
book   -> 2, 4, 9, 12
```

"rust AND book" = walk along both sorted lists and keep what is common: 4, 9. These **postings lists** are sorted and compressed (differences!). To handle phrases, note the positions as well.

## From text to terms

Text must be cut up and evened out, the *same way* for documents and queries:

1. **Tokenise**: cut into words. In Chinese and Japanese there are no spaces, and it takes a dictionary.
2. **Normalise**: lower case, accents.
3. **Stop words**: "the, of, and" used to be left out. Today they are usually kept ("to be or not to be").
4. **Stemming**: `running, runs → run`. By rules: fast, sometimes silly.
5. **Synonyms**: `laptop = notebook`.

## Ranking: which one is best?

Two ideas:

- **Term frequency** (TF): a document in which "rust" appears often is more about Rust.
- **Inverse document frequency** (IDF): rare words say more than common ones. In "the rust book", "the" is worth nearly nothing.

Multiplied together, they are called **TF-IDF**. The better version, a standard since the 1990s, is **BM25**. It adds *saturation* (the 20th occurrence counts much less than the second) and *length* (one hit in a short text is worth more).

\\[ \text{score}(d, q) = \sum_{t \in q} \log\Big(1 + \frac{N - n_t + 0.5}{n_t + 0.5}\Big) \cdot \frac{f_{t,d}\\,(k_1 + 1)}{f_{t,d} + k_1\\,(1 - b + b\\,|d| / L)} \\]

\\( N \\) documents, \\( n_t \\) of them contain the term \\( t \\), \\( f_{t,d} \\) is how often it is in \\( d \\), \\( L \\) is the average length. Usual: \\( k_1 = 1.2 \\), \\( b = 0.75 \\).

Here is a complete search engine:

```python
import math, re
from collections import Counter, defaultdict

docs = ["The Rust book teaches ownership and borrowing",
        "Rust on old cars: how to remove rust and stop rust",
        "A book about the sea",
        "The C book, the classic book about the C language"]

def terms(text): return [w.rstrip("s") for w in re.findall(r"\w+", text.lower())]

index, length = defaultdict(dict), {}
for i, d in enumerate(docs):
    words = terms(d); length[i] = len(words)
    for w, n in Counter(words).items(): index[w][i] = n
average = sum(length.values()) / len(docs)

def search(query, k1=1.2, b=0.75):
    score = Counter()
    for t in terms(query):
        found = index.get(t, {})
        idf = math.log(1 + (len(docs) - len(found) + 0.5) / (len(found) + 0.5))
        for i, f in found.items():
            score[i] += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * length[i] / average))
    return score.most_common(3)

for q in ("rust books", "the sea"):
    print(q)
    for i, s in search(q): print(f"   {s:.2f}  {docs[i]}")
```

```output
rust books
   1.12  The Rust book teaches ownership and borrowing
   1.02  Rust on old cars: how to remove rust and stop rust
   0.46  The C book, the classic book about the C language
the sea
   1.86  A book about the sea
   0.54  The C book, the classic book about the C language
   0.38  The Rust book teaches ownership and borrowing
```

Elasticsearch, OpenSearch and Solr are built on the library **Lucene**, and at its heart is this program, with twenty years of engineering around it.

## Meaning instead of words

"How do I get rid of corrosion?" finds nothing about rust: no common word. **Semantic search** turns texts into vectors (**embeddings**, see the LLM part), in which similar meaning lies close together. Then one looks for the nearest vectors.

Comparing with all of 100 million is too slow. **HNSW** builds a graph over several levels: from far to near, hopping each time to the neighbour that is closest to the goal. It finds *nearly* always the best ones, in milliseconds.

Vectors are weak at exact things: part numbers, names, rare terms. So do both, and merge (**hybrid search**). Then a slower, more precise model sorts the best 100 anew (**re-ranking**). This multi-stage structure, cheap filter first and expensive judgement for the few, is found in every large search and recommendation system.

## The web

Google's idea in 1998: do not look only at the text. A page is important if important pages link to it. **PageRank** is the stationary distribution of a random surfer, from the probability chapter.

A **crawler** goes along the links (breadth-first search with priorities), respects `robots.txt`, does not ask any host too often, and recognises near-duplicates (**SimHash, MinHash**).

## Is my search good?

- **Precision**: how many of the results are relevant?
- **Recall**: how many of the relevant ones have been found?
- **NDCG**: are the good ones at the top?

Collect 50 real queries with judged results. Without that, you cannot tell whether a change is an improvement. Online: which position is clicked, how often do people reword the query?

## In practice

- To begin with, the full-text search of PostgreSQL (`tsvector` + GIN) or SQLite FTS5 is enough. For typing errors: `pg_trgm`.
- A separate search engine is a *copy* of the data. How does it stay up to date? By CDC from the log, not by "write to both".
- **Suggestions while typing**: trie, or n-grams from the beginning of words.
- **Typing errors**: edit distance (dynamic programming), limited to 1–2.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Corpus, document, term | All texts; one; a unit of text |
| Inverted index, postings | Word → documents; the lists |
| Analyzer, tokenizer | Turns text into terms |
| TF-IDF, BM25 | Classic ranking formulas |
| Facet | Counts by category beside the results |
| ANN, HNSW | Approximate nearest neighbours; a method |
| Hybrid search, re-ranking | Words and meaning; sorting anew |
| Precision, recall, NDCG | Measures of quality |
| Learning to rank | A model learns the order from clicks |

## Exercises

1. In the program, `rstrip("s")` is a very crude stemmer. Which words does it damage?
2. Add phrase search: `"rust book"` only if side by side.
3. A result is relevant in 8 of 10 cases, and there are 40 relevant documents overall. Precision and recall?

<details><summary>Answers</summary>

1. "class" → "cla", "gas" → "ga", "this" → "thi". As long as queries are treated the same way, much of it still works. Trouble comes when two different words become equal.
2. Store positions: `index[w][i] = [3, 17]`. Check whether a position p of the first word has p+1 in the second.
3. 80% and 20%.

</details>

## Going deeper

- *Introduction to Information Retrieval*, Manning, Raghavan and Schütze. Free online.
- *Relevant Search*, Turnbull and Berryman.
- "The Anatomy of a Large-Scale Hypertextual Web Search Engine", Brin and Page.
