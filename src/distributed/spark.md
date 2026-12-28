# Hadoop, Spark and what a job really does

[Batch processing](batch.md) explained the idea: split the data, compute where it lies, shuffle, combine. This chapter is about working with it: what the names in job adverts stand for, what happens when you run a Spark job, and why it takes two hours instead of five minutes.

## The family

Hadoop (2006) began as two things, storage and computing. The sharing out of machines (YARN) became a third with version 2. Each was later replaced separately:

| Task | Hadoop | Today |
|---|---|---|
| Storing | **HDFS** | object storage (S3) with Parquet files |
| Sharing out machines | **YARN** | Kubernetes, or a managed service |
| Computing | **MapReduce** | **Spark**, Trino, warehouses |
| Asking in SQL | **Hive** (SQL → MapReduce) | Spark SQL, **Trino** (formerly Presto), BigQuery, Snowflake |
| Table directory | **Hive Metastore** | still alive; Glue, Unity, Iceberg catalogues |
| Random access | **HBase** | still, or DynamoDB, Cassandra |

The important change: HDFS kept data and computation on the *same* machines, since the network was slow. Today the network is quick, so they're **separated**. You pay for storage all the time, and for computers only while something is running.

You'll still meet Hadoop in banks and authorities. New systems are rarely built with it.

## A Spark job

```python,no_run
orders = spark.read.parquet("s3://shop/orders/")            # 2 TB
people = spark.read.parquet("s3://shop/customers/")         # 50 MB

(orders
  .where("year = 2026")                                       # 1
  .join(people, "customer_id")                                # 2
  .groupBy("country").agg({"amount": "sum"})                  # 3
  .write.parquet("s3://shop/report/"))                        # only here does anything happen
```

Who does what:

- The **driver** runs your program, makes the plan and hands out work. One. If it dies, everything is over.
- **Executors** do the work, on many machines.
- The data are divided into **partitions**. One **task** = one partition × one step, on one core.
- A **stage** is everything that works without a shuffle. Each shuffle begins a new one.

What the optimiser (**Catalyst**) makes of it: the filter for the year goes *before* reading (whole directories `year=2025/` are skipped, **partition pruning**). Only the needed columns are read. The small customer table is sent to all executors (**broadcast join**), so no shuffle there. One shuffle is left: the grouping. So two stages.

## Partitions decide

Here is a tiny Spark that counts what costs something:

```python
import random
from collections import Counter, defaultdict
random.seed(7)

countries = ["DE"] * 60 + ["FR", "IT", "ES", "PL", "SE", "NO", "PT", "AT"] * 5
rows = [(random.choice(countries), random.randint(1, 100)) for _ in range(20000)]
partitions = [rows[i::8] for i in range(8)]                            # 8 tasks in the first stage

def shuffle(parts, key, n):
    out, moved = [[] for _ in range(n)], 0
    for p in parts:
        for r in p: out[sum(map(ord, key(r))) % n].append(r); moved += 1
    return out, moved
def report(name, moved, loads):
    print(f"{name:<34} moved {moved:>5} rows, tasks {sorted(loads, reverse=True)}, stage lasts {max(loads)}")

groups, moved = shuffle(partitions, lambda r: r[0], 4)                  # everything over the network, then add up
report("group without combining first", moved, [len(g) for g in groups])
truth = Counter()
for c, a in rows: truth[c] += a

partial = [list(sum((Counter({c: a}) for c, a in p), Counter()).items()) for p in partitions]   # add up locally first
groups, moved = shuffle(partial, lambda r: r[0], 4)
report("add up locally, then shuffle", moved, [len(g) for g in groups])

big = [(c, a, i % 4) for i, (c, a) in enumerate(rows)]                   # a join cannot add up first: skew remains
groups, moved = shuffle([big[i::8] for i in range(8)], lambda r: r[0], 4)
report("join, one country has 60%", moved, [len(g) for g in groups])
groups, moved = shuffle([big[i::8] for i in range(8)], lambda r: f"{r[0]}{r[2]}", 4)   # salt: DE0, DE1, DE2, DE3
report("join, key salted", moved, [len(g) for g in groups])
result = Counter()
for p in partial:
    for c, a in p: result[c] += a
assert result == truth
```

```output
group without combining first      moved 20000 rows, tasks [14995, 5005, 0, 0], stage lasts 14995
add up locally, then shuffle       moved    72 rows, tasks [40, 32, 0, 0], stage lasts 40
join, one country has 60%          moved 20000 rows, tasks [14995, 5005, 0, 0], stage lasts 14995
join, key salted                   moved 20000 rows, tasks [5042, 5033, 4967, 4958], stage lasts 5042
```

Three lessons that make up most of all Spark tuning:

1. **Combine locally before the shuffle.** `sum`, `count`, `max` do so by themselves. `groupByKey` or `collect_list` can't.
2. **The slowest task determines the stage.** With skew, 199 of 200 tasks are finished, and you wait for the last.
3. **Salting** spreads a heavy key. (Newer Spark versions divide such partitions themselves: **adaptive query execution**.)

## Why it's slow

Look in the **Spark UI** in this order:

| You see | Means | Try |
|---|---|---|
| One task much longer than the others | skew | broadcast, salt, AQE |
| Large *shuffle read/write* | too much is moved | filter earlier, fewer columns, broadcast |
| *Spill to disk* | partition doesn't fit in memory | more partitions |
| 200,000 tasks of 50 ms | too many tiny ones | `coalesce`, larger files |
| Reading takes for ever | thousands of small files | compact to 128–1000 MB |
| Python steps slow | rows travel between JVM and Python | built-in functions; vectorised UDFs |
| *Executor lost, OOM* | too much in one partition, or `collect()` | never fetch everything to the driver |

**The small-files problem** deserves its own sentence: a stream that writes one file per minute and partition gives over 500,000 files per partition after a year, and *listing* them takes longer than reading.

## Other tools of the same kind

- **Trino**: interactive SQL across several sources, keeps everything in memory, no repeating of parts. For seconds and minutes, not for hours.
- **Flink** was built for streams first. **Beam** lets you write one description for several engines.
- **Dask, Ray**: distributed Python, close to ML.
- **DuckDB, Polars**: these run on one machine. Begin here! Up to a few hundred GB they are often faster than a cluster, and always easier.

Managed: Databricks, EMR, Dataproc, BigQuery.

## Testing

Write transformations as functions from table to table, and test them with ten rows locally. Keep reading and writing outside. The job should be **repeatable**: overwrite a whole partition (`day=2026-12-28`) instead of appending. If it runs twice, nothing is there twice. That's idempotency again.

## Jargon you can now read

| Term | Meaning |
|---|---|
| HDFS, YARN, Hive | Storage; allocation of machines; SQL on top |
| Driver, executor | Plans; works |
| Job, stage, task | Everything for one result; up to the next shuffle; one partition |
| Transformation, action | Only plans; sets it off |
| RDD, DataFrame | Older, untyped by the optimiser; table with a plan |
| Shuffle, spill | Redistributing over the network; overflowing to disk |
| Partition pruning, predicate pushdown | Skipping directories; filtering while reading |
| Catalyst, AQE | Optimiser; adapting the plan while running |
| Skew, salting | Unequal distribution; splitting heavy keys |
| UDF | Your own function |
| EMR, Databricks | Managed Spark |

## Exercises

1. In the program, raise the number of target partitions from 4 to 16. What happens to the skewed join?
2. A daily job appends to a table. It breaks off and is started again. What's wrong, and how do you make it right?
3. Process a year of public data (say, New York taxi trips) with DuckDB on your laptop. When would you need Spark?

<details><summary>Answers</summary>

1. The largest task stays the same size: *one* key can only go to *one* partition. More partitions don't help against skew.
2. The part written before the crash is there twice. Write one partition per day and overwrite it, or use a table format with transactions (Iceberg, Delta).

</details>

## Going deeper

- *Learning Spark*, 2nd edition, Damji et al. Free from Databricks.
- "Resilient Distributed Datasets", Zaharia et al., 2012.
- *Hadoop: The Definitive Guide*, Tom White, if you have to maintain one.
