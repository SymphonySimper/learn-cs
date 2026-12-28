# Knowledge, logic and reasoning

A learned network *guesses* well. A logical system *concludes*: if the premises are right, so is the result, and it can say why. This tradition (**symbolic AI**) shaped the field for decades, was then considered dead, and lives on in databases, type checkers, tax software and knowledge graphs.

## Rules and facts

```text
parent(ada, ben).
parent(ben, cleo).
ancestor(X, Y) :- parent(X, Y).
ancestor(X, Z) :- parent(X, Y), ancestor(Y, Z).
```

"X is an ancestor of Z *if* X is a parent of Y and Y is an ancestor of Z." That's **Prolog** or **Datalog**. You describe *what holds*, not *how* to calculate it.

**Forward**: apply all rules until nothing new appears. **Backward**: start from the question, and look for what could prove it.

```python
facts = {("parent", "ada", "ben"), ("parent", "ben", "cleo"), ("parent", "cleo", "dan"), ("parent", "ben", "eva")}
rules = [  # (conclusion, premises); capital letters are variables
    (("ancestor", "X", "Y"), [("parent", "X", "Y")]),
    (("ancestor", "X", "Z"), [("parent", "X", "Y"), ("ancestor", "Y", "Z")]),
    (("siblings", "X", "Y"), [("parent", "P", "X"), ("parent", "P", "Y"), ("differ", "X", "Y")]),
]
def match(pattern, fact, known):
    if len(pattern) != len(fact): return None
    known = dict(known)
    for p, f in zip(pattern, fact):
        if p[0].isupper():
            if known.setdefault(p, f) != f: return None
        elif p != f: return None
    return known

def run(facts):
    why = dict.fromkeys(facts, "given")
    changed = True
    while changed:                                              # until nothing new appears: a fixed point
        changed = False
        for head, body in rules:
            options = [({}, [])]
            for premise in body:
                if premise[0] == "differ": options = [(k, u) for k, u in options if k[premise[1]] != k[premise[2]]]
                else: options = [(m, u + [f]) for k, u in options for f in list(why) if (m := match(premise, f, k)) is not None]
            for k, used in options:
                new = tuple(k.get(t, t) for t in head)
                if new not in why: why[new] = used; changed = True
    return why

why = run(facts)
def ask(*q): return sorted(f[1:] for f in why if match(q, f, {}) is not None)
print("ancestors of dan:", ask("ancestor", "X", "dan"))
print("siblings:", ask("siblings", "X", "Y"))
def explain(f, depth=0):
    print("  " * depth + " ".join(f), "(given)" if why[f] == "given" else "because")
    if why[f] != "given": [explain(u, depth + 1) for u in why[f]]
explain(("ancestor", "ada", "dan"))
```

```output
ancestors of dan: [('ada', 'dan'), ('ben', 'dan'), ('cleo', 'dan')]
siblings: [('cleo', 'eva'), ('eva', 'cleo')]
ancestor ada dan because
  parent ada ben (given)
  ancestor ben dan because
    parent ben cleo (given)
    ancestor cleo dan because
      parent cleo dan (given)
```

The last output is what no neural network can offer: a complete, checkable **explanation**.

Datalog always terminates and is of great use: analysing programs (CodeQL finds security holes this way), authorisation rules, recursive queries in SQL.

## Kinds of logic

- **Propositional**: knows only true and false. It is decidable, by SAT.
- **First-order**: "for all", "there exists". Expressive enough for mathematics. Not decidable: a proof is found if there is one, otherwise the search may run for ever.
- **Description logics**: a decidable middle. Basis for ontologies.
- **Temporal** (always, eventually) for verification. **Fuzzy**: degrees of truth.

**Closed world**: what isn't known is false (databases). **Open world**: it's *unknown* (Semantic Web). A frequent source of misunderstandings.

## Expert systems, and why they failed

In the 1970s and 80s, one wrote down experts' knowledge as rules. MYCIN (1976) recognised blood infections with 600 rules, as well as specialists. Companies invested billions. Then the **AI winter** came:

- **Knowledge acquisition**: experts can't say what they know. ("How do you recognise a face?")
- **Brittle**: one step outside the rules, and it's nonsense.
- **Maintenance**: rule 8000 contradicts rule 312.
- **Common sense** can't be listed. *Cyc* has been trying since 1984, with millions of rules.

It was the failure of this approach that made *learning* from examples so attractive.

But: where rules really are rules (tax, tariffs, eligibility, configuration), such **rule engines** are still the right choice.

## Knowledge graphs

Facts as triples: (Ada Lovelace, born in, London). Wikidata has over a billion. Behind the info boxes of search engines, for recommendations, in medicine. **RDF** is the format, **SPARQL** the query language, **ontology** the schema of what kinds of things and relationships there are.

Together with language models: the graph supplies verifiable facts, and the model reads questions and formulates.

## Uncertain knowledge: Bayesian networks

Logic knows only true and false. **Bayesian networks**: a graph of causes with probabilities. An example is "burglary → alarm ← earthquake". If the alarm sounds, both become more probable. If you hear of the earthquake, the burglary becomes less probable again (**explaining away**).

And **causality** (Judea Pearl): *seeing* isn't the same as *doing*. If the barometer falls, it will rain. If you push the needle down by hand, it won't. From data alone, you can't get from one to the other; you need an experiment or assumptions in the form of a causal graph.

```python
import random
random.seed(4)
# Severe cases get the medicine more often. Does the medicine help?
people = []
for _ in range(100_000):
    severe = random.random() < 0.5
    treated = random.random() < (0.8 if severe else 0.2)
    healthy = random.random() < (0.4 if severe else 0.8) + (0.1 if treated else 0)
    people.append((severe, treated, healthy))
def rate(t, group=None):
    v = [h for s, tr, h in people if tr == t and (group is None or s == group)]
    return sum(v) / len(v)
print(f"all:     with {rate(True):.0%}, without {rate(False):.0%}   <- seems to do harm!")
for g, name in [(True, "severe"), (False, "mild")]: print(f"{name:<8} with {rate(True, g):.0%}, without {rate(False, g):.0%}")
adjusted = lambda t: sum(rate(t, g) * 0.5 for g in (True, False))
print(f"adjusted effect: {adjusted(True) - adjusted(False):+.0%} (truth: +10%)")
```

```output
all:     with 58%, without 72%   <- seems to do harm!
severe   with 50%, without 40%
mild     with 90%, without 80%
adjusted effect: +10% (truth: +10%)
```

**Simpson's paradox**. No larger data set and no better model helps against it. You have to know that severity influences both.

## Bringing both together

**Neuro-symbolic**: networks for perceiving and guessing, symbols for concluding and checking. A language model that writes a program and runs it is an example. AlphaProof: the network guesses proof steps, and Lean checks them. The strengths complement each other: *invent* freely, *check* strictly.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Knowledge base, inference engine | Facts and rules; what draws conclusions |
| Forward / backward chaining | From the facts; from the question |
| Unification | Making two patterns equal |
| Horn clause | Rule with one conclusion |
| Fixed point | Nothing new is added |
| Ontology, triple | Schema of knowledge; subject–predicate–object |
| Confounder | Common cause of both |
| do(x) | Intervene, not just observe |
| GOFAI | "Good old-fashioned AI" |

## Exercises

1. Write a rule for "cousin".
2. Write `ancestor` as a recursive SQL query.
3. Ice-cream sales and drownings rise together. Draw the causal graph.

<details><summary>Answers</summary>

1. `cousin(X,Y) :- parent(A,X), parent(B,Y), siblings(A,B).`
3. Summer → ice cream, summer → swimming → drowning. No arrow between the two.

</details>

## Going deeper

- *Artificial Intelligence: A Modern Approach*, part III.
- *The Book of Why*, Judea Pearl; *Causal Inference: What If*, Hernán and Robins (free).
- *The Power of Prolog*, Markus Triska (free online).
- learndatalogtoday.org.
