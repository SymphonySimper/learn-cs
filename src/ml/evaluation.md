# Evaluating honestly

"Our model has 99% accuracy." For a disease that 1% of people have, the program `return "healthy"` manages that too. Measuring is harder than training, and most failed ML projects failed here.

## The four cases

| | predicted yes | predicted no |
|---|---|---|
| **really yes** | hit (TP) | missed (FN) |
| **really no** | false alarm (FP) | correct (TN) |

- **Precision** = TP / (TP + FP): of those reported, how many are real?
- **Recall** = TP / (TP + FN): of the real ones, how many were found?
- **F1**: combines both, as their harmonic mean.
- **Accuracy**: the share of correct ones. Only makes sense if the classes are of similar size.

Precision and recall pull in opposite directions. If you report everyone, recall is 100%, but precision is terrible. Which one matters depends on the *costs*. For cancer screening, recall matters more. For a spam filter, precision does.

## The threshold

Models give a probability. When does it become a "yes"? 0.5 is no law of nature. If a missed case costs 100 and a false alarm 1, then report from about 1% on.

```python
import random
random.seed(5)
# 2% of 5000 payments are fraud; the model's score is higher for these, but overlaps
data = [(min(1, max(0, random.gauss(0.7, 0.15))), 1) if random.random() < 0.02
        else (min(1, max(0, random.gauss(0.3, 0.15))), 0) for _ in range(5000)]
positives = sum(y for _, y in data)
print(f"always 'no': accuracy {1 - positives / len(data):.1%}")

def counts(threshold):
    tp = sum(1 for s, y in data if s >= threshold and y)
    return tp, sum(1 for s, y in data if s >= threshold and not y), positives - tp
print("limit  precision  recall  cost (missed 100, false alarm 5)")
for t in (0.3, 0.5, 0.6, 0.7, 0.8):
    tp, fp, fn = counts(t)
    print(f"{t:>5}  {tp / (tp + fp):>9.0%}  {tp / positives:>6.0%}  {100 * fn + 5 * fp:>6}")

fraud = [s for s, y in data if y]; honest = [s for s, y in data if not y]
auc = sum((f > h) + 0.5 * (f == h) for f in fraud for h in honest) / len(fraud) / len(honest)
print(f"AUC {auc:.3f}: a random fraud ranks above a random honest payment that often")
```

```output
always 'no': accuracy 98.2%
limit  precision  recall  cost (missed 100, false alarm 5)
  0.3         4%     99%   12300
  0.5        15%     92%    3075
  0.6        36%     77%    2730
  0.7        64%     50%    4730
  0.8        92%     25%    6910
AUC 0.964: a random fraud ranks above a random honest payment that often
```

Accuracy is useless here. **AUC** measures the *order*, independent of the threshold. But with rare cases, it looks too good; the **precision–recall curve** is more honest there.

## Calibrated

If a model says "70%", is it right in 70% of such cases? A **calibrated** model lets you decide by expected costs. Boosting and neural networks are often too sure of themselves. This can be corrected afterwards with a small function (Platt scaling, *temperature*).

## Numbers instead of categories

- **MAE**: the mean absolute error. You can say it in words: "on average 3 °C off".
- **RMSE**: punishes large outliers.
- **R²**: which share of the variation is explained?

## Cross-validation

What if you have little data? Divide into 5 parts, train five times on four of them, test on the fifth, average. You also see the *spread*. If model A has 0.81 ± 0.03 and B 0.82 ± 0.03, then you don't know which is better.

- **Time series**: always train on the past, test on the future.
- **Groups**: all rows of a patient on the *same* side.

## Is the difference real?

90% against 91% on 100 examples: one single case. The uncertainty of a proportion is about \\( \sqrt{p(1-p)/n} \\). At n=100, that's ±3%. Compare models on the *same* examples, and count where they differ (**bootstrap**: draw from the test set again and again with replacement, and see how the difference spreads).

Anyone who tries 20 variants finds one that is "significantly" better by chance.

## Look at the errors

The most valuable hour of the project: read 100 errors, and sort them into heaps. "40% are blurred photos, 25% are *wrong labels*, …". Now you know what to do. No number tells you that.

Also evaluate *by group*: a model with 95% overall may have 70% for dark skin or for Scottish accents.

## Offline is not online

A better number in testing doesn't mean that users are happier. The final word goes to an **A/B test**: half of the users get the new one. Decide beforehand: which measure, how many people, how long. And do not stop as soon as it looks good.

### What goes wrong in A/B tests

- **What do you draw lots for?** Users, not page views. Otherwise the same person sees both.
- **Sample ratio mismatch**: planned 50:50, got 50.8:49.2 with a million people. That isn't chance, but a bug (the new page crashes before counting, say). Throw the result away, look for the bug.
- **Guardrails**: measures that must *not* get worse: loading time, cancellations, complaints.
- **Novelty**: new things get clicked because they're new. Run for at least two whole weeks.
- **Mutual influence**: drivers in group A take rides from group B. In that case, divide by city or by period instead.

**And if you can't draw lots?** "Users of feature X stay longer" doesn't show that X *causes* it: perhaps loyal ones find it. Something behind both is a **confounder**. A help is **difference-in-differences**: compare the *change* in Bavaria, where it was introduced, with the change in Hesse, where it wasn't. It assumes that both would otherwise have developed in parallel, so look at the time before.

## Fairness

If two groups have different base rates, then several reasonable ideas of fairness (equal hit rates, equally calibrated) *cannot* all hold at the same time. This is a theorem, not a question of effort. So somebody must *decide*, and it should not be the programmer alone.

## Goodhart

"When a measure becomes a target, it ceases to be a good measure." If a model is optimised for clicks, it delivers clickbait. If the public test set is known, sooner or later someone trains on it.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Confusion matrix | The table of the four cases |
| Precision, recall, F1 | See above |
| ROC, AUC | Curve over all thresholds; area below it |
| Calibration | Stated probabilities are right |
| Cross-validation, fold | Repeated dividing; one part |
| Stratified | Same class proportions in each part |
| Baseline, ablation | Simple comparison; leaving out one component |
| Holdout | Retained data |
| A/B test, guardrail metric | Comparison with users; what must not get worse |
| SRM | Groups are not divided as planned: a bug |
| Guardrail metric | Must not get worse |
| Confounder | Hidden common cause |
| Difference-in-differences | Comparing changes, not levels |

## Exercises

1. A test with 99% recall and 95% specificity; 1 in 1000 is ill. How high is the precision?
2. A colleague normalises the entire data set first, and then divides into training and test. What's the mistake?
3. Your model beats the old one offline by 5%, and in the A/B test nothing changes. Name three possible reasons.

<details><summary>Answers</summary>

1. 0.99 / (0.99 + 49.95) ≈ 2%. (Bayes, from the probability part.)
2. The mean of the test data has flowed into training: a small leak.
3. The measure has nothing to do with the benefit; the test data are old, or come from the choices of the old model; the difference isn't visible to users; the test was too short.

</details>

## Going deeper

- *Trustworthy Online Controlled Experiments*, Kohavi, Tang and Xu.
- *Evaluating Machine Learning Models*, Alice Zheng (short, free).
- *Fairness and Machine Learning*, Barocas, Hardt and Narayanan. Free online.
