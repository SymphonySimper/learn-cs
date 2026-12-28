# Looking at data

"Sign-ups fell by 12% yesterday. Why?" Sooner or later, every engineer is asked something like this. [Statistics](statistics.md) gave you the tools for uncertainty. This chapter is about the craft around it: bringing data into shape, cutting them the right way, drawing them honestly, and not being fooled, least of all by yourself.

## A table with a rule

A **data frame** is a table in memory: named columns, each with one type. In Python, pandas and Polars provide it. In R, it is built in. It's SQL with other clothes on ([a later chapter](../databases/sql.md)), and you may use whichever you prefer. DuckDB runs SQL directly on CSV files.

Most trouble disappears if the table is **tidy**: *one row per observation, one column per variable.*

```text
untidy:  country  2024  2025  2026        tidy:  country  year  sales
         DE         5     7     9                DE       2024     5
         FR         3     4     4                DE       2025     7 …
```

On the left, "year" is hidden in the column names. You can't filter, group or draw by it. **Melting** (*unpivot*) leads from left to right, and **pivoting** back, for people to read.

Five operations carry almost everything: **filter** rows, **choose/calculate** columns, **group and summarise**, **join**, **sort**.

## First look, then calculate

With every new data set, before any question:

1. *What is one row?* Is it an order, an order line, or a day? If you can't say it in one sentence, stop.
2. How many rows? How many should there be?
3. For each column: type, smallest, largest, how many empty, how many different.
4. Twenty random rows, read with your own eyes. (Not the first twenty, which are often special.)
5. Draw the distribution.

What turns up: age 999, dates in 1970 (that's zero), "Berlin" and "berlin ", amounts sometimes in cents, test accounts, duplicates.

**Missing values** have reasons. Is income missing by chance, or because those with a high one don't like to say? Dropping rows distorts the picture in the second case. Filling with 0 is almost always wrong. **Outliers**: a mistake, or the most interesting row of all? Look at it before you delete it, and write down that you did.

After each **join**: has the number of rows changed? A duplicate key on the right side multiplies rows silently, and sums become too large. It's the most common error in reports.

## Averages hide

```python
from statistics import mean, median, stdev
def bar(xs, lo, hi, n=12):
    counts = [0] * n
    for x in xs: counts[min(n - 1, int((x - lo) / (hi - lo) * n))] += 1
    return "".join(" ▁▂▃▄▅▆▇█"[min(8, round(8 * c / max(counts)))] for c in counts)

import random; random.seed(4)
data = {"even":       [random.gauss(100, 15) for _ in range(2000)],
        "two groups": [random.gauss(random.choice([85, 115]), 4) for _ in range(2000)],
        "long tail":  [70 + random.expovariate(1 / 30) for _ in range(2000)]}
for name, xs in data.items():
    p95 = sorted(xs)[int(0.95 * len(xs))]
    print(f"{name:<11} mean {mean(xs):5.1f}  median {median(xs):5.1f}  p95 {p95:5.1f}  |{bar(xs, 40, 180)}|")
```

```output
even        mean 100.2  median 100.2  p95 125.2  |  ▁▄▇█▅▂    |
two groups  mean 100.7  median 107.1  p95 120.9  |   ▆▃▁█▁    |
long tail   mean 100.7  median  91.1  p95 164.5  |  ▅█▆▄▃▂▁▁ ▁|
```

Three times almost the same mean, three quite different worlds. With "two groups", *nobody* is average. So: show the distribution, or at least median and p95.

## Cutting: Simpson's paradox

The most useful question of all is "is it the same in every group?"

```python
rows = [("mobile", "old", 200, 10), ("mobile", "new", 800, 48), ("desktop", "old", 800, 160), ("desktop", "new", 200, 44)]
def rate(keep):
    seen = sum(r[2] for r in rows if keep(r)); bought = sum(r[3] for r in rows if keep(r))
    return f"{bought / seen:6.1%}"
for device in ("mobile", "desktop"):
    print(f"{device:<8}", *(f"{page}: {rate(lambda r: r[0] == device and r[1] == page)}" for page in ("old", "new")))
print(f"{'together':<8}", *(f"{page}: {rate(lambda r: r[1] == page)}" for page in ("old", "new")))
```

```output
mobile   old:   5.0% new:   6.0%
desktop  old:  20.0% new:  22.0%
together old:  17.0% new:   9.2%
```

The new page is better on mobile *and* on desktop, yet worse overall. No arithmetic error: the new one was shown mostly on phones, where little is bought anyway. That's **Simpson's paradox**. A changed *mix* looks like a changed *behaviour*.

This gives the method for "why did the number move?":

1. **Is it real?** Did the measuring change, are data missing, is it a public holiday? (Very often, that's it.)
2. **Is it unusual?** Compare with the same weekday in the last eight weeks, not with yesterday.
3. **Take it apart**: number = visitors × rate × value. Which factor moved?
4. **Cut** the data by country, device, version, source, and new or old users. Is it everywhere, or in one place?
5. **When exactly?** What happened at that hour? Was there a deployment, a campaign or an outage?

## Drawing

Choose according to the *question*:

| Question | Picture |
|---|---|
| How does it change over time? | line |
| Which is larger? | bars, sorted, horizontal if the names are long |
| How is it distributed? | histogram; box plots for several groups |
| Are two things related? | scatter plot |
| Parts of a whole? | stacked bars; a pie only for 2–3 parts |
| Two dimensions with one value? | heat map |
| Just one number? | the number, large, with a comparison |

Why bars rather than pies? People are good at comparing **positions** and **lengths**, poor at angles and areas, and hopeless with colour shades.

How one deceives, usually without intending to:

- **Bars that don't begin at 0.** Then 101 looks twice as large as 100. (Lines may do so, since there it's about the shape.)
- **Two y-axes.** By choosing the scales, you can make any two curves "correlate".
- **Selected period.** What did it look like before?
- **Cumulative curves** always rise. Even if nobody comes any more.
- **Rainbow colours** invent borders. One in twelve men has a colour vision deficiency: use brightness too, and label directly instead of a legend.

**Logarithmic scale**: equal distances = equal *factors*. Right for growth and for values between 1 and a million. State it clearly, since many read it wrongly.

A good title says the *finding*: not "Sales by month", but "Sales have stood still since March".

## Product numbers

- **Funnel**: 1000 visit → 300 put in the basket → 90 pay. Where do most drop out?
- **Cohort**: group by the *start month*, and follow each group. Only this shows whether the product is getting better:

```text
started   month 0   1    2    3
Jan         100%   40%  30%  28%     ← levels off: some stay
Feb         100%   45%  36%
Mar         100%   52%               ← each cohort better than the one before
```

- **Retention**: who's still there after n days. The total number of users can grow while everyone leaves, as long as advertising brings in new ones.
- **DAU/MAU**: the number of active users per day or month. Define "active" honestly.

**Vanity metrics** can only rise (registrations ever). Ask of each number: *what would we do differently if it were half as large?* Nothing? Then leave it out.

## Being repeatable

**Notebooks** mix code, results and text. They are good for exploring. The trap: cells run in any order, and the state is what you clicked together. Before showing anybody: *restart and run all*.

Never change the raw data. The path from raw data to chart is a script in Git. Write down the assumptions next to the result: "without test accounts, UTC, until 27 December".

And if a result is surprisingly good: look for the mistake. (*Twyman's law*: any figure that looks interesting is usually wrong.)

## Jargon you can now read

| Term | Meaning |
|---|---|
| Data frame | Table with typed columns in memory |
| Tidy, long / wide | One row per observation; many rows / many columns |
| Melt, pivot | Wide → long; back |
| EDA | Exploratory data analysis: looking first |
| Imputation | Filling in missing values |
| Fan-out (join) | Rows multiplied by duplicate keys |
| Simpson's paradox | The whole says the opposite of each part |
| Segment, dimension, measure | Subgroup; what one cuts by; what one adds up |
| Box plot, histogram, heat map | Median with spread; frequencies; values as colour |
| Funnel, cohort, retention, churn | Drop-out by step; same start; stayed; left |
| DAU, MAU | Active daily, monthly |
| North star metric | The one main number |

## Exercises

1. Average order value rises from 40 to 44. Name three quite different explanations and how to tell them apart.
2. Take any public CSV file, and do the five first steps with DuckDB or Polars.
3. Find a bad chart in the news. Sketch a better one.

<details><summary>Answers</summary>

1. Prices rose (same baskets, more money); customers with small orders have left (*number* of orders falls); one large customer (median unchanged). Or shipping is now included.

</details>

## Going deeper

- *Storytelling with Data*, Cole Nussbaumer Knaflic: drawing for others.
- *The Visual Display of Quantitative Information*, Edward Tufte: the classic.
- *R for Data Science*, Wickham et al. Free online, worthwhile even if you use Python.
- *How to Lie with Statistics*, Darrell Huff, 1954.
