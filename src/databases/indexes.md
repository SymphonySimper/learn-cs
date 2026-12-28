# Indexes

An index turns a query of 10 seconds into one of 1 millisecond. A missing index is the most frequent cause of slow applications, and too many are the second most frequent of slow writes.

## What it is

The index at the end of a book: sorted by keyword, with page numbers. Without it, you read all pages. A database index is an additional B-tree, sorted by one or more columns, that points to the rows.

SQLite tells you what it plans to do:

```python
import sqlite3, time
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE events(id INTEGER PRIMARY KEY, user INT, day INT, kind TEXT, note TEXT)")
db.executemany("INSERT INTO events(user, day, kind, note) VALUES (?,?,?,?)",
               ((i * 7919 % 50_000, i % 365, "abcd"[i % 4], "x" * 50) for i in range(400_000)))

def run(title, sql):
    plan = db.execute("EXPLAIN QUERY PLAN " + sql).fetchone()[3]
    begin = time.perf_counter()
    for _ in range(5): db.execute(sql).fetchall()
    print(f"{(time.perf_counter() - begin) * 200:8.3f} ms  {title}: {plan}")

q = "SELECT note FROM events WHERE user = 77 AND day > 300"
run("no index", q)
db.execute("CREATE INDEX by_user ON events(user)")
run("user", q)
db.execute("CREATE INDEX by_user_day ON events(user, day)")
run("user, day", q)
run("covering", "SELECT user, day FROM events WHERE user = 77")
run("second column only", "SELECT note FROM events WHERE day = 300")
run("function", "SELECT note FROM events WHERE user + 0 = 77")
```

```text,sample
  19.819 ms  no index: SCAN events
   0.014 ms  user: SEARCH events USING INDEX by_user (user=?)
   0.009 ms  user, day: SEARCH events USING INDEX by_user_day (user=? AND day>?)
   0.004 ms  covering: SEARCH events USING COVERING INDEX by_user_day (user=?)
  20.880 ms  second column only: SCAN events
  26.543 ms  function: SCAN events
```

`SCAN` means "read everything". `SEARCH ... USING INDEX` means "jump there".

## Several columns

An index on `(user, day)` is sorted like a phone book: by surname, and by first name within the same surname. Therefore it helps with:

- `user = 77`: yes.
- `user = 77 AND day > 300`: yes, very well.
- `day = 300` alone: the index does not help. It is like searching a phone book for all people called Anna.

This is the **leftmost prefix** rule. The guideline for the order: first the columns with `=`, then the one with a range or for sorting. After the first range, the following columns no longer help to narrow the search.

Since the index is sorted, it also saves sorting: `WHERE user = 77 ORDER BY day DESC LIMIT 10` reads just 10 entries.

**Covering index**: if all wanted columns are in the index, the table is not visited at all (index-only scan).

## Why an index is not used

- **A function on the column**: `WHERE lower(email) = ...`, `WHERE date(created) = ...`. The index is sorted by `email`, not by `lower(email)`. Create the index on the *expression*, or rewrite the condition: `created >= '2026-01-01' AND created < '2026-01-02'`.
- **`LIKE '%abc'`**: there is no beginning to search for. `'abc%'` works.
- **Types do not match**, and the column gets converted.
- **Too many hits.** If half of the table fits, then reading all in sequence is *faster* than half a million jumps. The database is right.
- **Outdated statistics.** `ANALYZE` helps.

**Selectivity**: what fraction does the condition leave? An index on `email` is worth a lot, one on a boolean usually nothing, unless the wanted value is rare. Then take a **partial index**: `CREATE INDEX ON jobs(created) WHERE status = 'open'`. Small, and contains just what is needed.

## What they cost

Each `INSERT` must update *each* index. Ten indexes: eleven trees. In addition: storage, and memory in the buffer pool. Databases count the use of each index; delete those that are never used. `(user)` is superfluous if `(user, day)` exists.

Foreign keys: the *referred-to* side automatically has an index. The *referring* one often doesn't (in PostgreSQL). Then every delete of a customer scans the entire order table.

## Other kinds

| Kind | For |
|---|---|
| B-tree | equality, ranges, sorting: the default |
| Hash | only equality |
| GIN (inverted) | many values per row: words in texts, JSON, arrays |
| GiST, R-tree | areas and points: "restaurants near me" |
| BRIN | tiny: smallest and largest value per block range; for time series |
| Bitmap | few distinct values, analytics |
| HNSW, IVF | nearest vectors: similarity search with embeddings |

For two-dimensional space, a B-tree on `(x, y)` does not help well: it finds a strip, not a rectangle. An R-tree nests rectangles. Or you lay a curve through the plane (**geohash**, Hilbert curve), so that neighbours mostly have similar numbers.

## How to proceed

1. Find the slow queries (`pg_stat_statements`, slow query log). What counts is duration × frequency.
2. `EXPLAIN (ANALYZE, BUFFERS)`.
3. Look for scans over many rows with few results.
4. Create the index, and measure again.
5. With realistic amounts of data. On your laptop with 100 rows, everything is fast.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Full table scan, seq scan | Read everything |
| Index scan / index-only scan | Jump with / without visiting the table |
| Composite index, leftmost prefix | Several columns; usable from the left |
| Covering | Contains all that is needed |
| Selectivity, cardinality | Fraction of hits; number of distinct values |
| Partial, expression index | Only some rows; on a computed value |
| Sargable | A condition for which an index can be used |
| Hot | Frequently used data, in memory |

## Exercises

1. Which index for `WHERE shop = 5 AND status = 'open' AND created > X ORDER BY created`?
2. A table has indexes on `(a)`, `(a,b)`, `(b)`, `(a,b,c)`. Which are superfluous?
3. Pages of a list get slower the further you turn. Why, and what helps?

<details><summary>Answers</summary>

1. `(shop, status, created)`. Equalities first, the range last, and it is sorted too.
2. `(a)` and `(a,b)`: both are prefixes of `(a,b,c)`.
3. `OFFSET` reads and discards all previous rows. Keyset pagination with an index on the sort column.

</details>

## Going deeper

- *use-the-index-luke.com*: everything about indexes, for all common databases.
- PostgreSQL documentation, "Indexes" and "Using EXPLAIN".
