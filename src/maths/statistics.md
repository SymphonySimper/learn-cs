# Statistics

Probability goes from the model to the data: "the coin is fair, so what will I see?" Statistics goes the other way: "this is what I saw, so what is the coin like?" You need it for benchmarks, A/B tests, monitoring and machine learning.

## Describing data

- The **mean** is the sum divided by the count. Outliers drag it along.
- The **median** is the middle value once sorted. Outliers barely move it.
- A **percentile**: p99 = 800 ms means that 99% of values are at most 800 ms.

For response times, never trust the mean. Take nine requests of 10 ms and one of 2 seconds: the mean is 209 ms, which describes nobody's experience. Report the **p50** (typical), the **p95** and **p99** (the unlucky), and the maximum.

Percentiles are not averages, so you cannot average them. The mean of the p99 of ten servers is not the p99 of the whole. You must combine the data, or histograms of it, first.

```c
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

int cmp(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

double percentile(const double *sorted, int n, double p) {
    int rank = (int)ceil(p / 100 * n);       /* the nearest-rank method */
    return sorted[rank < 1 ? 0 : rank - 1];
}

int main(void) {
    double ms[] = {12, 10, 11, 9, 14, 10, 13, 2000, 11, 10};
    int n = 10;
    double sum = 0, squares = 0;
    for (int i = 0; i < n; i++) sum += ms[i];
    double mean = sum / n;
    for (int i = 0; i < n; i++) squares += (ms[i] - mean) * (ms[i] - mean);
    qsort(ms, n, sizeof *ms, cmp);
    printf("mean %.0f, std dev %.0f\n", mean, sqrt(squares / (n - 1)));
    printf("p50 %.0f, p90 %.0f, p99 %.0f\n", percentile(ms, n, 50),
           percentile(ms, n, 90), percentile(ms, n, 99));
}
```

```output
mean 210, std dev 629
p50 11, p90 14, p99 2000
```

Why do we divide by n − 1 for the standard deviation? The distances are measured from the mean of *this sample*, which sits a little closer to the data than the true mean does. Dividing by n − 1 corrects for that. For large n it makes no difference.

**Always plot the data.** Two groups of response times, one at 5 ms (cache hits) and one at 200 ms (misses), have a mean at a value that never occurs. A histogram shows it at once.

## Samples and populations

You want to know about all users (the **population**) and can measure some (the **sample**). Two different errors can occur:

- **Sampling error** comes from luck. It shrinks with more data, like \\( 1/\sqrt{n} \\).
- **Bias**, from the way you chose. It does **not** shrink with more data. A million answers from people who like surveys tell you about people who like surveys.

**Survivorship bias** is the most famous kind. In the Second World War, returning bombers had holes in the wings and the fuselage but few in the engines. The advice of Abraham Wald was to armour the engines. The planes that were hit there had not come back.

A **confidence interval** states the uncertainty. For a mean, the 95% interval is roughly

\\[ \bar{x} \pm 1.96 \frac{s}{\sqrt{n}} \\]

Strictly, "95%" describes the method: if you repeated the whole procedure many times, 95% of the intervals would contain the true value.

## Testing a hypothesis

You change a button. The old page converted 500 of 10,000 visitors, and the new one 550 of 10,000. Is it better, or lucky?

1. Assume that nothing changed. This is the **null hypothesis**.
2. Compute the chance to see a difference at least this large under that assumption. This is the **p-value**.
3. If it is small (by custom, below 0.05), call the result **statistically significant**.

For two proportions, measure the difference in units of its standard error:

\\[ z = \frac{p_1 - p_2}{\sqrt{p(1-p)\left(\frac{1}{n_1} + \frac{1}{n_2}\right)}} \\]

Here p = 0.0525 and z ≈ 1.58, which gives p ≈ 0.11. This is not significant. You would see such a difference about one time in nine even if the button did nothing.

What a p-value is **not**: it is not the probability that the null hypothesis is true, and not the size of the effect. With enough data, a uselessly tiny difference becomes significant. Report the size and its interval, not only "significant".

Two kinds of mistakes:

| | Nothing is there | Something is there |
|---|---|---|
| You say "effect" | **Type I**, false positive | correct |
| You say "no effect" | correct | **Type II**, false negative |

The **power** of a test is its chance to find a real effect. Decide on the sample size *before* the experiment, so that the effect you care about would be found.

## How people fool themselves

- **Peeking.** You look at the test each day and stop as soon as p < 0.05. That gives you many chances to be lucky. False positives can go from 5% to well above 20%.
- **Multiple comparisons.** Test 20 metrics and one will be "significant" by chance.
- **p-hacking.** Trying different groupings until something works.
- **Regression to the mean.** Your worst day is usually followed by a better one, whatever you did. Whatever you tried that day looks like a cure.
- **Simpson's paradox.** A treatment can win in every subgroup and lose overall, if the groups differ in size. Whether to look at the groups or the total depends on what causes what.

## Correlation

The **correlation** r goes from −1 to 1 and measures how well a straight line describes the relation of two variables. Zero does not mean "no relation". It means no *linear* one.

Correlation does not show causation. If A goes with B, then perhaps A causes B, or B causes A, or C causes both (a **confounder**). It may also be chance, or an effect of how you selected the data. The clean way out is a **randomised experiment**: if chance decides who gets the change, nothing else can differ systematically. That is why A/B tests are worth the trouble.

## Benchmarking honestly

This is where a programmer needs statistics most often:

1. Run many times. Look at the whole distribution, not one number.
2. For a pure computation, the *minimum* or median is a good summary: noise from other programs only ever makes it slower.
3. Alternate A, B, A, B instead of all A and then all B. Machines heat up and slow down.
4. Say what you measured: hardware, compiler flags, data size.
5. Check that the compiler did not delete your code because nobody used the result.
6. Do not wait for one request to finish before you schedule the next, when you test latency under load. If the server stalls for a second, you fail to send, and so fail to record, all the requests that would have suffered. This is called **coordinated omission**.

## Two schools

**Frequentists** treat the unknown as a fixed number, and probability as a long-run frequency. **Bayesians** describe their uncertainty itself as a distribution, and update it with Bayes' theorem. The Bayesian answer ("a 94% chance that B is better") is often what people want, but it needs a prior. Both are useful. In discussions of A/B testing tools you will see this argument often.

**Maximum likelihood** connects to machine learning: choose the parameters that make the observed data most probable. Fitting a line with least squares is the same as maximum likelihood when the noise is normal. Training a language model is maximum likelihood too.

## Jargon you can now read

| Term | Meaning |
|---|---|
| p50, p99 | Percentiles: 50% or 99% of values are at most this |
| Tail latency | The slowest few percent |
| Statistically significant | Unlikely to be luck alone. Says nothing about being important |
| Null hypothesis | "Nothing is going on" |
| Confounder | A hidden cause of both things |
| A/B test | A randomised experiment on users |
| Effect size | How big the difference is |
| MLE | Maximum likelihood estimate |
| Bootstrap | Estimating uncertainty by resampling your own data |

## Exercises

1. Benchmark: old 100 ms ± 15, new 97 ms ± 15 (standard deviations), 10 runs each. Is the new one faster?
2. A dashboard shows p99 = 1 s for a service, and every page calls it 20 times. What share of pages has at least one call at or above 1 s?
3. Users of the dark theme stay longer. Should you make dark the default to increase the time people stay?
4. How many samples do you need to get the average ten times more exact?

<details><summary>Answers</summary>

1. You cannot tell. The standard error of each mean is 15/√10 ≈ 4.7, and that of the difference is about 6.7, more than twice the difference you saw.
2. \\( 1 - 0.99^{20} \approx 18\\% \\).
3. Not from this. Heavy users are more likely to find the setting at all. Run an experiment.
4. A hundred times as many.

</details>

## Going deeper

- *Statistics*, Freedman, Pisani and Purves. Hardly any formulas, and very clear thinking.
- *Trustworthy Online Controlled Experiments*, Kohavi, Tang and Xu. The A/B testing book.
- "How NOT to Measure Latency", a talk by Gil Tene.
