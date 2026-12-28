# Natural language processing

**NLP** is about computers and human language. Large language models (the next part) have changed it so much that some think everything before is history. It isn't: the *tasks* have remained the same, the vocabulary too, and for many of them a small, classic method is a thousand times cheaper and good enough.

## Why language is hard

- **Ambiguous** at every level. "I saw the man with the telescope." Who has it?
- **World knowledge**: "The trophy didn't fit into the suitcase because it was too big." What was?
- **Same meaning, other words**; same words, other meaning (irony).
- Everything has exceptions, and language changes.

## The levels, and their tasks

| Level | Question | Task |
|---|---|---|
| Characters, words | Where does a word end? | **Tokenising** |
| Forms | *ran, runs* → *run* | **Stemming** (cut off), **lemmatising** (look up) |
| Word class | Verb or noun? | **Part-of-speech tagging** |
| Sentence structure | Who does what to whom? | **Parsing**: dependency trees |
| Names | Person, place, company? | **Named entity recognition** (NER) |
| Meaning | *bank*: river or money? | **Word sense disambiguation**, embeddings |
| References | Whom does *she* mean? | **Coreference** |
| Whole texts | Topic? Mood? | **Classification, sentiment** |
| Text → text | | **Translation, summary, answering questions** |

## Text as numbers: TF-IDF

The simplest useful representation: a **bag of words**. You count the words, and forget their order. But "the" is everywhere and says nothing. So weight: frequent *in this text* (**TF**), rare *in the others* (**IDF**):

\\[ \text{tfidf}(w, d) = \text{tf}(w, d) \cdot \log \frac{N}{\text{df}(w)} \\]

```python
import math, re
from collections import Counter

docs = {"cooking": "Heat the oil in the pan, add the onions and stir until the onions are golden. Add salt.",
        "sailing": "Pull the sail tight, watch the wind and keep the boat on course. The wind turns quickly.",
        "coding":  "The function reads the file, and the parser returns one tree. Write tests for the parser."}
def words(t): return re.findall(r"[a-z]+", t.lower())
tf = {n: Counter(words(t)) for n, t in docs.items()}
df = Counter(w for c in tf.values() for w in c)
def weight(c): return {w: n * math.log(len(docs) / df[w]) for w, n in c.items() if df[w]}
vec = {n: weight(c) for n, c in tf.items()}
for n, v in vec.items(): print(f"{n:<8} is about {sorted(v, key=lambda w: (-v[w], w))[:3]}")

def cosine(a, b):
    size = lambda v: math.sqrt(sum(x * x for x in v.values())) or 1
    return sum(x * b.get(w, 0) for w, x in a.items()) / size(a) / size(b)
for q in ["is the wind good for my boat", "my parser fails on this file", "fry vegetables"]:
    s = {n: round(cosine(weight(Counter(words(q))), v), 2) for n, v in vec.items()}
    print(f"{q!r}: {s}")
```

```output
cooking  is about ['add', 'onions', 'are']
sailing  is about ['wind', 'boat', 'course']
coding   is about ['parser', 'file', 'for']
'is the wind good for my boat': {'cooking': 0.0, 'sailing': 0.46, 'coding': 0.16}
'my parser fails on this file': {'cooking': 0.0, 'sailing': 0.15, 'coding': 0.48}
'fry vegetables': {'cooking': 0.0, 'sailing': 0.0, 'coding': 0.0}
```

The last question shows the limit: "fry vegetables" shares no *word* with the cooking text. For this you need embeddings ([sequences](sequences.md)).

TF-IDF + logistic regression classifies texts (spam, topics, language, support tickets) in microseconds, on one core, explainably. *Always your first attempt.*

## Finding names: labelling sequences

NER is a decision per word, but neighbours depend on each other. Usual form **BIO**: B = begins, I = inside, O = outside:

```text
Ada    Lovelace  lived in London
B-PER  I-PER     O     O  B-LOC
```

The classic method is a **hidden Markov model** (or CRF). It asks two questions: how well does the word fit the label, and how well does the label follow the one before? The best *entire sequence* is found by **Viterbi**, dynamic programming:

```python
import math

train = ["the/D dog/N barks/V", "a/D man/N saw/V the/D dog/N", "the/D old/A man/N walks/V", "dogs/N like/V walks/N",
         "the/D saw/N cuts/V", "a/D walks/N guide/N likes/V the/D old/A dog/N"]
start, follow, emit = {}, {}, {}
tags = sorted({p.split("/")[1] for s in train for p in s.split()})
for s in train:
    prev = None
    for p in s.split():
        w, t = p.split("/")
        table, key = (start, t) if prev is None else (follow, (prev, t))
        table[key] = table.get(key, 0) + 1
        emit[t, w] = emit.get((t, w), 0) + 1
        prev = t
def log(table, key, group): return math.log((table.get(key, 0) + 0.1) / (sum(v for k, v in table.items() if group(k)) + 1))    # smoothed

def viterbi(sentence):
    ws = sentence.split()
    best = {t: (log(start, t, lambda k: True) + log(emit, (t, ws[0]), lambda k: k[0] == t), [t]) for t in tags}
    for w in ws[1:]:
        best = {t: max(((s + log(follow, (p, t), lambda k: k[0] == p) + log(emit, (t, w), lambda k: k[0] == t), path + [t])
                        for p, (s, path) in best.items()), key=lambda x: x[0]) for t in tags}
    return " ".join(f"{w}/{t}" for w, t in zip(ws, max(best.values(), key=lambda x: x[0])[1]))

for s in ["the man walks", "the walks", "a man saw the saw"]: print(viterbi(s))
```

```output
the/D man/N walks/V
the/D walks/N
a/D man/N saw/V the/D saw/N
```

"saw" is once a verb and once a noun, and "walks" too. The surroundings decide, although the word is the same. Today one would take a small transformer with a label per token (**BERT**, fine-tuned), or the finished models in **spaCy**.

## Judging texts

**Sentiment**: is a text positive or negative? Lists of words ("great" +1) fail at "not great" and "great, broken again". Trained models handle the first, and the second remains difficult.

**Topic modelling** (LDA): find topics without labels. Today more often: embeddings + clustering + have a language model name the groups.

## Translating

Rules (1950s) → statistics on parallel texts (1990s) → encoder–decoder with attention (2014; attention was *invented* for this) → transformers → large models. Measured with **BLEU** (overlapping n-grams with a human translation): cheap, coarse. **COMET** and human judgement are better.

## Speech

**Recognition** (ASR) goes from sound to spectrogram to transformer to text (Whisper). Measured with **word error rate** = edit distance / number of words. Difficult: noise, dialects, several at once (**diarisation**: who speaks when?), proper names. **Synthesis** (TTS): text → spectrogram or audio tokens → waveform.

A voice assistant is a chain: wake word → end of speech → ASR → model → TTS. Answering within 500 ms is only possible by overlapping the steps.

## Classic, or a large model?

| | Classic / small model | Large language model |
|---|---|---|
| Cost per million texts | cents to a few dollars | hundreds to thousands |
| Latency | under 10 ms | 0.3–5 s |
| Examples needed | hundreds to thousands | none to a few |
| New categories | retrain | change the prompt |
| Repeatable, auditable | yes | limited |

A pattern that proves itself: have the large model *label* 5000 examples, check a sample yourself, train a *small* one on them, and run that.

For extracting: regular expressions for what has a fixed form (order numbers, dates), models for the rest.

## Everyday hygiene

Unicode normalisation, recognising the language, removing HTML *before* everything else. Words are not separated by spaces in Chinese, Japanese and Thai. And "removing stop words" is a habit from times of scarce memory; it throws away "not".

## Jargon you can now read

| Term | Meaning |
|---|---|
| Corpus | Collection of texts |
| Stemming, lemma | Cutting off; basic form |
| Stop words | Frequent words with little content |
| Bag of words, TF-IDF | Counting; weighting |
| POS, NER, BIO | Word classes; names; labelling scheme |
| Dependency parse | Tree of who belongs to whom |
| Coreference | Several expressions, one thing |
| HMM, CRF, Viterbi | Models for sequences; finding the best one |
| LDA, topic model | Finding topics without labels |
| BLEU, ROUGE, WER | Measures: translation, summary, speech recognition |
| Intent, slot | What the user wants; the details for it |
| ASR, TTS, diarisation | Speech to text; back; who's speaking |

## Exercises

1. Build a language recogniser from frequencies of letter triples. 50 lines are enough for five languages.
2. "Not bad at all": what does a word-list sentiment say? Which feature would repair it?
3. You're to sort 2 million support mails into 12 categories. Describe the way, including how you measure success.

<details><summary>Answers</summary>

2. Negative ("not", "bad"). Pairs of words (bigrams) as features: `not_bad`.
3. Label 500 by hand (two people, measure agreement); baseline TF-IDF + logistic regression; if necessary, more labels by a large model with spot checks; precision and recall *per category*; the unsure ones to people.

</details>

## Going deeper

- *Speech and Language Processing*, Jurafsky and Martin. Free online, *the* book.
- *Natural Language Processing with Transformers*, Tunstall et al.
- spaCy's free course (course.spacy.io).
