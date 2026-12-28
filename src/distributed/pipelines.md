# Data pipelines, lakehouses and governance

A company has a shop database, a payment provider, an advertising account and support tickets. The boss asks: "Did the campaign bring in customers who stay?" The answer lies in four systems, with four ideas of what a customer is. **Data engineering** is the craft of making one trustworthy table out of this every morning.

## The path

```text
sources  →  ingest  →  raw  →  cleaned  →  modelled  →  dashboards, ML, back into tools
(databases,  (batch,   (exactly  (types,     (star schema,
 APIs, logs)  CDC)      as it came) no doubles)  business terms)
```

The three layers are also called **bronze, silver, gold**. *Always keep the raw data*: if you find a mistake in the cleaning after half a year, you can recalculate everything.

**ETL**: transform the data *before* loading. **ELT**: load first, then transform in the warehouse with SQL. Since storage and computing became cheap, ELT has won.

## Getting data out

- **Full copy**: copy everything each night. This is simple and robust. Begin like that.
- **Incremental**: fetch only "everything with `updated_at` > yesterday". Misses *deleted* rows, and rows whose transaction was still open at that moment.
- **CDC** (change data capture, Debezium): read the database's log. Sees everything, incl. deletions, and hardly loads the source.

APIs of others: limits, paging, silent changes. Tools with hundreds of connectors (Fivetran, Airbyte) save dull work.

## Orchestration

Forty steps that depend on each other: a DAG, once more. **Airflow, Dagster, Prefect** start them in the right order, repeat failures, and show what is red. **dbt** does the same for SQL transformations: each model is a `SELECT`, and the dependencies follow from the `ref()`s, with tests and documentation.

The most important property is that a run belongs to a *period*, and not to "now":

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.executescript("""
  CREATE TABLE raw (id INTEGER, day TEXT, customer TEXT, cents INTEGER, loaded TEXT);
  CREATE TABLE revenue (day TEXT, cents INTEGER, orders INTEGER);
  INSERT INTO raw VALUES (1,'2026-12-01','ada',500,'01'), (2,'2026-12-01','ben',700,'01'), (2,'2026-12-01','ben',700,'01'),
                         (3,'2026-12-02','ada',900,'02'), (4,'2026-12-02',NULL,100,'02');
""")

def checks(day):
    q = lambda sql: db.execute(sql, (day,)).fetchone()[0]
    yield "rows exist", q("SELECT count(*) > 0 FROM raw WHERE day = ?")
    yield "no negative amounts", q("SELECT count(*) = 0 FROM raw WHERE day = ? AND cents < 0")
    yield "customer always known", q("SELECT count(*) = 0 FROM raw WHERE day = ? AND customer IS NULL")

def run(day):
    failed = [name for name, ok in checks(day) if not ok]
    if failed: return f"{day}: STOPPED, {failed}"                          # better no number than a wrong one
    with db:                                                               # delete and insert in one transaction
        db.execute("DELETE FROM revenue WHERE day = ?", (day,))
        db.execute("""INSERT INTO revenue SELECT day, sum(cents), count(*) FROM
                      (SELECT DISTINCT id, day, customer, cents FROM raw WHERE day = ?) GROUP BY day""", (day,))
    return f"{day}: {db.execute('SELECT cents, orders FROM revenue WHERE day = ?', (day,)).fetchone()}"

print(run("2026-12-01"))
print(run("2026-12-01"), " <- a second run changes nothing")
print(run("2026-12-02"))
db.execute("INSERT INTO raw VALUES (5,'2026-12-01','cleo',300,'03')")        # an order of 1 December arrives on the 3rd
print(run("2026-12-01"), " <- recalculated with the late one")
db.execute("UPDATE raw SET customer = 'dan' WHERE id = 4")
for day in ("2026-12-01", "2026-12-02"): print("backfill", run(day))
print("rows in the result:", db.execute("SELECT count(*) FROM revenue").fetchone()[0])
```

```output
2026-12-01: (1200, 2)
2026-12-01: (1200, 2)  <- a second run changes nothing
2026-12-02: STOPPED, ['customer always known']
2026-12-01: (1500, 3)  <- recalculated with the late one
backfill 2026-12-01: (1500, 3)
backfill 2026-12-02: (1000, 2)
rows in the result: 2
```

**Backfill** (recalculating the past) is then the same command with older dates. **Late data** always come: decide how many days back you recalculate each night.

## Lake, warehouse, lakehouse

- **Warehouse** (Snowflake, BigQuery, Redshift): tables, SQL, transactions. Convenient, closed.
- **Data lake**: files in object storage. It is cheap and open, and takes any format. Without discipline it becomes a **data swamp**.
- **Lakehouse**: files as in the lake, with a layer above that turns them into proper tables: **Apache Iceberg, Delta Lake, Hudi**.

How does a pile of files become a table with transactions? By a small file that says *which* files belong to it:

```text
catalogue: "orders → metadata v42"        ← changed atomically (compare and swap)
metadata v42 → snapshot → manifests → list of Parquet files with min/max per column
```

Writing: put down new files, write new metadata, swap the pointer. Readers see the old state or the new one, never half. It's exactly Git (→ [Git](../engineering/git.md)), for tables. So you also get **time travel** (yesterday's state), changing the schema, and skipping files by min/max. And several engines (Spark, Trino, DuckDB) can work on the *same* data.

## Quality

Dashboards that are *slightly* wrong are worse than none. So test them like code:

- **Freshness**: did anything come today? **Volume**: as many rows as usual? **Schema**: columns the same? **Values**: unique, not empty, in the range? **Distribution** shifted?
- **Data contract**: the team that owns the source promises a form, and is told *in its own CI* if it breaks it. Most breakdowns arise because somebody renamed a column without knowing who's reading it.

## Governance

A dull word for good questions: What data do we have? Whose are they? Who may see them? Where does this number come from? How long do we keep it?

- **Catalogue**: search engine for tables, with owners and descriptions.
- **Lineage**: the path from the dashboard back to the source. Shows what breaks if you change something.
- **Personal data**: mark it, encrypt or replace it (**pseudonymise**), delete it on request, also in all copies. It's easiest if they don't get into the lake at all.
- **One definition**: what is an "active customer"? A **semantic layer** keeps formulas in one place, so that two departments don't report two numbers.

**Data mesh** (Zhamak Dehghani, 2019): instead of one central data team as a bottleneck, each specialist team delivers its data as a *product*, with an owner and guarantees, on a common platform. An organisational idea like microservices, and with the same warning: it helps large companies, and overwhelms small ones.

## How large does it have to be?

Up to a few hundred GB: Postgres replica + DuckDB or BigQuery + dbt + cron. This carries most companies for years. The hard part isn't the technology, but agreeing on what the numbers mean.

## Jargon you can now read

| Term | Meaning |
|---|---|
| ETL, ELT | Transform before / after loading |
| Reverse ETL | From the warehouse back into tools |
| CDC | Reading changes from the log |
| Bronze, silver, gold | Raw; cleaned; ready for use |
| Orchestrator, DAG | Starts steps in order; their graph |
| Backfill, late data | Recalculating the past; arrived too late |
| Data lake, lakehouse | Files; files with table properties |
| Table format | Iceberg, Delta: which files form the table |
| Lineage, catalogue | Origin; directory |
| Data contract | Promise about form and quality |
| Data mesh, data product | Decentral responsibility; its unit |
| SCD type 2 | Keep old values with a validity period |

## Exercises

1. Why does `run` delete before it inserts? What would happen in case of a crash in between?
2. "Incremental with `updated_at`" loses a row whose transaction began at 23:59 and ended at 00:01. How?
3. Customers move. A report should show revenue by the place of residence *at the time of the order*. How do you store it?

<details><summary>Answers</summary>

1. So that a second run doesn't double anything. A crash rolls the transaction back: the old state remains.
2. `updated_at` is 23:59, but at the export at 00:00 the row was still invisible. The next run only looks for newer times. Remedy: overlap by an hour and remove duplicates, or CDC.
3. SCD type 2: one row per place with `valid_from` and `valid_to`, and join by the order date.

</details>

## Going deeper

- *Fundamentals of Data Engineering*, Reis and Housley.
- *The Data Warehouse Toolkit*, Ralph Kimball: modelling, still valid.
- "Functional Data Engineering", Maxime Beauchemin: why runs should be repeatable.
- The Iceberg table specification. Surprisingly readable.
