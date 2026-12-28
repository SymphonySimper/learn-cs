# Column stores and data warehouses

"Show order 17" and "turnover per region and month over five years" are entirely different questions. The first touches one row and all of its columns. The second touches all rows, and three of their columns. For the second kind there is a whole world of its own.

## OLTP and OLAP

| | OLTP (transactions) | OLAP (analysis) |
|---|---|---|
| Question | one order | patterns over all |
| Rows touched | few | millions to billions |
| Columns | all | few |
| Writing | constantly, single | in large batches |
| Who | the application | analysts, dashboards |
| Storage | rows | **columns** |

If an analyst starts a large query on the production database, the shop gets slow. So the data is copied into its own system.

## Column by column

```text
rows:     | 1 Paris 20 | 2 Paris 90 | 3 London 50 | ...
columns:  | 1 2 3 ... | Paris Paris London ... | 20 90 50 ... |
```

Three advantages:

**1. Read less.** 3 of 100 columns: 3% of the data.

**2. Compress better**, since like stands beside like. Dictionary (`Paris` → 0), **run-length** (0 × 5000), difference to the previous one, few bits per value. Factors of 5 to 20.

**3. Compute faster.** A tight loop over an array of numbers: caches and SIMD, from the machine part. Some filters even run directly on the compressed data.

```python
import random, struct, time
random.seed(1)
n = 300_000
cities = ["Berlin", "London", "Paris", "Rome"]
data = sorted((random.randrange(4), random.randrange(100)) for _ in range(n))
rows = [{"city": cities[c], "amount": a, "note": "..."} for c, a in data]

runs = []                                       # the city column: value and length
for c, _ in data:
    if runs and runs[-1][0] == c: runs[-1][1] += 1
    else: runs.append([c, 1])
amounts = bytes(a for _, a in data)             # under 256: one byte each

t = time.perf_counter()
by_rows = sum(r["amount"] for r in rows if r["city"] == "Paris")
t_rows = time.perf_counter() - t
t = time.perf_counter()
start = 0
for c, length in runs:                          # only one comparison per run!
    if cities[c] == "Paris": by_columns = sum(amounts[start:start + length])
    start += length
t_cols = time.perf_counter() - t
print(by_rows == by_columns, f"runs: {len(runs)}, rows {t_rows*1e3:.1f} ms, columns {t_cols*1e3:.1f} ms")
```

```text,sample
True runs: 4, rows 9.6 ms, columns 0.3 ms
```

Sorting makes the runs long. The disadvantage: to insert or change *one* row, you must touch 100 columns. So one writes in blocks, like an LSM-tree.

**Zone maps**: for each block, the smallest and largest value are noted. `WHERE day > '2026-01-01'` skips all blocks whose maximum is below that. With sorted data that is nearly everything.

## Star schema

```text
              dim_date
                 |
dim_product -- fact_sales -- dim_customer
                 |
              dim_shop
```

In the middle, a long, narrow **fact table**: one row for each event, with numbers and foreign keys. Around it, wide **dimension tables** that describe. This is less normalised than you learned it, and rightly so: here, few write, and all read.

**Slowly changing dimensions**: if a customer moves, do last year's sales count for the old city? Usually yes. So keep several versions of the customer, with "valid from, to".

## How data gets there

**ETL** stands for extract, transform, load. Today **ELT** is more common: load the raw data, and transform them within the warehouse with SQL (dbt). The raw data remains, and one can change one's mind.

It is a graph of dependent jobs, run each night by an **orchestrator** (Airflow, Dagster). Rules: each job is **idempotent** (runs twice without harm), works on one period (partition), and checks its results.

## Storage and computing separated

In the past, the data lay on the computers that computed. Today it is in an **object store** (S3), cheap and unlimited, and computers are rented when needed: Snowflake, BigQuery. If nobody asks, you pay only for storage.

- **Parquet**: an open column format as a file. With zone maps and compression.
- **Data lake**: many such files in an object store. The danger is a "data swamp", where nobody knows what is in it.
- **Table formats** (Iceberg, Delta Lake): bring transactions, versions and schema changes to these files. The combination is called **lakehouse**.
- **Arrow**: the same idea for columns in memory, so that programs can exchange data without converting.

## Tools

- **DuckDB**: "SQLite for analysis". One library, reads Parquet and CSV directly, manages hundreds of gigabytes on a laptop. Try it first.
- **ClickHouse**: server, extremely fast, for live dashboards over events.
- **BigQuery, Snowflake, Redshift**: large warehouses in the cloud.
- **Spark**: for work that goes beyond SQL, on many machines.

Most "big data" is not big. If it fits on one SSD, one computer is enough, and it is faster than a cluster that spends its time coordinating.

## Approximate answers

Counting distinct visitors exactly needs all of them in memory. **HyperLogLog** (algorithms part) needs 12 KB for an error of 1%. Quantiles with t-digest, sampling with 1% of the rows. For a dashboard, that is nearly always good enough.

## Jargon you can now read

| Term | Meaning |
|---|---|
| OLTP, OLAP | Daily business; analysis |
| Data warehouse, mart | Central store for analysis; a section of it |
| Fact, dimension, star schema | Events; descriptions; the arrangement |
| ETL, ELT | Order of transforming and loading |
| Partition pruning | Leaving out whole parts |
| Late materialisation | Assembling rows only at the very end |
| Cube, rollup, drill-down | Sums prepared by several dimensions; coarser; finer |
| Data lineage | Where a number comes from |
| HTAP | Both kinds in one system |

## Exercises

1. A table: 1 billion rows, 50 columns of 8 bytes. How much does a query over 2 columns read, by rows and by columns?
2. How would you store a sorted column of timestamps with one value per second?
3. The night job crashed half-way and is started again. What must hold?

<details><summary>Answers</summary>

1. 400 GB against 16 GB, and with compression perhaps 2 GB.
2. Differences: 1, 1, 1, … and those as a run: "1 × n". A few bytes for everything.
3. No rows may appear twice. Usual way: delete the partition of the day and write it anew, in one transaction.

</details>

## Going deeper

- *The Data Warehouse Toolkit*, Ralph Kimball: star schemas.
- "The Design and Implementation of Modern Column-Oriented Database Systems", Abadi et al.
- "Big Data is Dead", Jordan Tigani (blog).
