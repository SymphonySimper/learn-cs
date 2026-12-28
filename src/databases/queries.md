# How a query runs

You write *what* you want. Something has to decide *how*: which table first, which index, which join method. The difference between a good and a bad plan is often a factor of 10,000. This chapter follows a query through the machine.

## The stations

```text
SQL text -> parser -> syntax tree -> check names and types
         -> logical plan (relational algebra)
         -> optimiser -> physical plan -> executor -> rows
```

The front half is a compiler as in the languages part. The optimiser, too, is a relative of what you saw there.

## The executor

The classic model (**Volcano**): each operation is an iterator with `next()`. The top one asks the one below for one row, which asks the next. In Python, these are generators:

```python
def scan(table):
    for row in table: yield row
def where(rows, test):
    for r in rows:
        if test(r): yield r
def nested_loop(outer, inner, on):
    for a in outer:
        for b in inner:
            if on(a, b): yield {**a, **b}
def hash_join(build, probe, key):
    buckets = {}
    for b in build: buckets.setdefault(b[key], []).append(b)
    for p in probe:
        for b in buckets.get(p[key], []): yield {**b, **p}
def limit(rows, n):
    for _, r in zip(range(n), rows): yield r

users = [{"uid": i, "name": f"u{i}"} for i in range(1000)]
orders = [{"uid": i * 7 % 1000, "amount": i % 50} for i in range(5000)]
compared = 0
def same(a, b):
    global compared; compared += 1
    return a["uid"] == b["uid"]

slow = list(nested_loop(users, orders, same))
fast = list(hash_join(users, orders, "uid"))
print(len(slow), len(fast), f"{compared:,} comparisons against {len(users) + len(orders):,} steps")
print(list(limit(where(hash_join(users, scan(orders), "uid"), lambda r: r["amount"] > 48), 1)))
```

```output
5000 5000 5,000,000 comparisons against 6,000 steps
[{'uid': 343, 'name': 'u343', 'amount': 49}]
```

Since every step pulls only what it needs, `LIMIT 1` ends the entire work early. Analytical databases pass on blocks of about 1000 values instead of single rows (**vectorised**), or generate machine code for each query (**JIT**).

## Joins

| Method | Idea | Good when |
|---|---|---|
| Nested loop | for each row on the left, search on the right | few rows on the left, index on the right |
| Hash join | the smaller table into a hash table, then go through the larger | large, equality, no useful index |
| Merge join | both sorted, then side by side | already sorted, or range conditions |

If the hash table does not fit into memory, both sides are partitioned to disk by hash. Sorting works the same way: sort pieces and merge them (**external merge sort**).

## The optimiser

Two kinds of decision.

**By rules**, nearly always right: apply filters as early as possible (**predicate pushdown**), read only the needed columns, compute constants in advance, turn subqueries into joins.

**By cost**: ten tables can be joined in millions of orders. For each candidate it *estimates* the number of rows and from that the cost, and it searches with dynamic programming (System R, 1979, the method still used today).

The estimate comes from **statistics**: number of rows, distinct values, most frequent values, histograms. `city = 'Paris'` with 100 cities: probably 1%.

And here is the weak point. For `city = 'Paris' AND country = 'France'` it multiplies 1% × 2% as if they were independent. They aren't. Such errors multiply with each join. If it expects 3 rows, it takes a nested loop. If 3 million come, you wait for ever.

So the most important question when reading a plan:

> **Where do *estimated* and *actual* numbers of rows lie far apart?**

## Reading a plan

```text
Nested Loop  (rows=3) (actual rows=48210 loops=1)              <- the estimate is far off
  -> Seq Scan on orders o  (rows=3) (actual rows=48210)
       Filter: status = 'open' AND region = 7
       Rows Removed by Filter: 951790                           <- an index would help
  -> Index Scan on customers c  (rows=1) (actual rows=1 loops=48210)
```

Read from the inside out. `loops=48210` means that this step was carried out that many times, and the times given apply to one of them. What to do: `ANALYZE`; extended statistics on dependent columns; an index on `(region, status)`; or rewrite the query.

## Prepared statements

Parsing and planning cost time, and for small queries more than executing. A **prepared statement** saves it on repeats. Sometimes a plan that suits the typical value does not suit a special one (one customer with half of all orders). If a query is "sometimes slow", think of that.

## ORMs and query builders

Rows are flat, objects have references. An **ORM** (object-relational mapper: Hibernate, ActiveRecord, SQLAlchemy, Prisma) translates between them. What's inside:

- **Identity map**: the same row is loaded once, and gives the same object.
- **Unit of work**: remember what was changed, and write everything together at the end.
- **Lazy loading**: `order.customer` queries only on access. Convenient, and the cause of **N+1**: 100 orders, 100 further queries. **Eager loading**: say beforehand what you need (`include`, `joinedload`).

The dispute is old. In favour of an ORM: there is less routine code, it helps with migrations, and it is safe from injection. Against it: you don't see what happens, and for reports you fight against the tool. The sober position is to use it for loading and saving single things, and to write SQL for everything that reads many. And switch on the query log during development.

Between them: **query builders** (Knex, jOOQ, Diesel) put SQL together with types, and **generators** (sqlc, SQLx) go the other way: *you* write SQL, and the tool checks it against the database and produces typed functions. For many teams that's the best of both.

## Connections

Each connection to PostgreSQL is a process of its own with several MB. Opening one costs several round trips. So use a **connection pool**. And smaller than you think: with 8 cores, 20 active connections are often faster than 200, since these only wait for each other. PgBouncer sits between when there are many application servers.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Logical / physical plan | What; how |
| Cost-based optimiser | Chooses by estimated effort |
| Cardinality estimate | Expected number of rows |
| Predicate pushdown | Filtering as early as possible |
| Build / probe side | The hash table; the one going through it |
| Spill to disk | Memory was not enough |
| Vectorised execution | Blocks of values instead of rows |
| Plan cache | Storage for finished plans |
| Hint | An instruction to the optimiser (PostgreSQL deliberately has none) |
| ORM | Translates between rows and objects |
| Lazy / eager loading | Upon access; in advance |

## Exercises

1. 10 rows on the left, 10 million on the right with an index on the join column. Which method? What if there are 5 million on the left?
2. After a large import, all queries are suddenly slow. What do you do first?
3. Why can the optimiser not simply try out all join orders with 20 tables?

<details><summary>Answers</summary>

1. Nested loop with the index: 10 searches. With 5 million: hash join.
2. `ANALYZE`. The statistics still describe the old state.
3. There are 20! ≈ 2.4 · 10¹⁸ orders for just the simplest form of plan. Above a limit (12 in PostgreSQL), it uses heuristics or random search.

</details>

## Going deeper

- CMU 15-445, the lectures on execution and optimisation.
- "How Good Are Query Optimizers, Really?", Leis et al. (paper).
- explain.dalibo.com displays PostgreSQL plans graphically.
