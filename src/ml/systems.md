# ML in production

Google engineers drew a diagram in 2015: in the middle a tiny black box, "ML code". Around it, huge: collecting data, checking, features, serving, monitoring. This chapter is about the huge part.

## The life cycle

```text
question → data → training → evaluation → delivery → monitoring ─┐
   ↑                                                              │
   └──────────────── the world has changed ←──────────────────────┘
```

Ordinary software breaks when somebody changes it. A model breaks when nobody does anything, because the *world* moves on.

## First: does it need ML?

What's the decision that improves? What does a mistake cost? How good is a simple rule? What happens with the prediction? A model with 95% that nobody uses is worth nothing.

## Data

Most of the time goes here.

- **Versions**: which data went into which model? Without this, nothing can be repeated.
- **Checks**, like tests for code: ranges, missing values, distribution compared with yesterday.
- **Labels**: write *instructions*, have several people label the same thing, and measure how often they agree. If people agree only 80% of the time, no model will reach 95%.
- **Active learning**: let people label what the model is *unsure* of.

**Training–serving skew**: in training, the average was calculated in Python over the finished day; live, in Java over the last 23 hours. Subtly different, and quality drops without any error message. Remedies: the *same* code for both, or log the features live and train on exactly these. A **feature store** does this systematically. Important there: *point-in-time correct*, only values as they were known at that moment.

## Delivery

- **Batch**: calculate everything overnight, and store it in a table. This is the simplest way, and it is enough surprisingly often.
- **Online**: per request, in milliseconds.
- **On the device**: private, offline, no server costs. Small models.

Introduce it as in the back-end part: **shadow** (runs along, nobody sees it) → **canary** (1%) → everyone. With a way back, and a *rule* as a fallback if the model fails.

## Monitoring

The truth often comes late (was the loan repaid? in two years). So watch other things in the meantime:

- inputs: has the distribution changed (**data drift**)?
- outputs: does it suddenly say "yes" twice as often?
- the truth, as soon as it comes.
- and the usual: latency, errors.

```python
import math, random
random.seed(8)

def psi(reference, now, bins=10):
    """Population stability index: how much has a distribution shifted?"""
    edges = [sorted(reference)[len(reference) * i // bins] for i in range(1, bins)]
    def shares(v):
        counts = [0] * bins
        for x in v: counts[sum(x >= e for e in edges)] += 1
        return [max(c / len(v), 1e-4) for c in counts]
    return sum((n - r) * math.log(n / r) for r, n in zip(shares(reference), shares(now)))

training = [random.gauss(40, 10) for _ in range(5000)]                                     # age of the customers
for week, (mean, spread) in enumerate([(40, 10), (41, 10), (44, 11), (52, 12)], 1):
    value = psi(training, [random.gauss(mean, spread) for _ in range(1000)])
    print(f"week {week}: PSI {value:.2f}", "ok" if value < 0.1 else "watch" if value < 0.25 else "ALARM")
```

```output
week 1: PSI 0.01 ok
week 2: PSI 0.01 ok
week 3: PSI 0.16 watch
week 4: PSI 1.03 ALARM
```

**Retraining** happens on a schedule, or when drift is found. Automated, but with a gate: the new one must be better on fixed tests.

Beware of **feedback loops**: the model determines which data come into being. If you only grant loans to those whom the model considers good, you'll never learn whether the others would have paid.

## Compute

Training is matrix multiplication, so what counts is: GPUs or TPUs, memory bandwidth, network between them.

**Number formats**: training in `bf16` instead of `f32`: half the memory, more than twice as fast. For inference `int8` or 4 bits: **quantisation**, small loss ([explained slowly later](../llm/quantisation-by-hand.md)).

**When it doesn't fit on one GPU:**

| | What's divided | When |
|---|---|---|
| **Data parallel** | the batch; each has the whole model, gradients are averaged | the model fits |
| **Sharded** (FSDP, ZeRO) | also weights and optimiser state | it doesn't fit quite |
| **Tensor parallel** | individual matrices | very large, fast connection |
| **Pipeline parallel** | layers | very large, over several machines |

Averaging gradients (**all-reduce**) costs communication. **Checkpoints**, since with thousands of GPUs one fails every few hours.

Making inference cheaper: larger batches, quantisation, **distillation** (a small pupil learns from the large teacher), **pruning**, caching, compiling (ONNX Runtime, TensorRT).

The most frequent waste: the GPU waits for data. Look at the utilisation first.

## Tools

There are tools for each part. Experiments: MLflow, Weights & Biases. Pipelines: Airflow, Dagster. Models: Hugging Face. Frameworks: PyTorch, JAX. Begin with a script, a table of results and a cron job. Add everything else when it hurts.

**Notebooks** are excellent for exploring and bad for production: cells run in any order, so the state is not repeatable. Move finished parts into modules with tests.

**AutoML**: a search over methods, settings and features, often with a mixture of the best at the end (AutoGluon, auto-sklearn, or the cloud's offers). For tables it gives a strong baseline in an hour. It doesn't take the important work off you: asking the right question, clean data, no leakage.

## Responsibility

- **Model card**: what for, on which data, where it fails.
- **Personal data** may be extractable from the model.
- A human in the loop for decisions about people, with real power and enough time to object.
- **EU AI Act**: obligations according to risk class.

## Jargon you can now read

| Term | Meaning |
|---|---|
| MLOps | Operating models |
| Drift: data, concept | The inputs change; the relationship changes |
| Feature store | One source of features for training and use |
| Training–serving skew | Different calculation in both |
| Shadow, champion/challenger | Runs along; old against new |
| Model registry | Directory of versions |
| Quantisation, distillation | Fewer bits; small learns from large |
| Data / model parallelism | Dividing the batch / the model |
| All-reduce | Summing over all machines |
| AutoML | Automatic search for model and settings |

## Exercises

1. Distinguish: (a) more older customers come. (b) older customers suddenly buy differently. Which is data drift, which concept drift, and which can you see without labels?
2. A model with 70 billion parameters: how much memory for f32, bf16, 4 bits?
3. Build an entire cycle: daily weather from a public source, prediction for tomorrow, check it the day after, table of errors. Compare it with "as today".

<details><summary>Answers</summary>

1. (a) data drift, visible in the inputs; (b) concept drift, only recognisable with the truth.
2. 280, 140, 35 GB. For training with Adam, about four times the amount in f32.

</details>

## Going deeper

- *Designing Machine Learning Systems*, Chip Huyen.
- "Hidden Technical Debt in Machine Learning Systems", Sculley et al., 2015.
- "Rules of Machine Learning", Martin Zinkevich (Google). Rule 1: don't be afraid to launch a product without ML.
- Full Stack Deep Learning (free course).
