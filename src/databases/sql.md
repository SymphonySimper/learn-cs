# SQL from the basics to window functions

SQL is fifty years old and more in demand than ever. Many developers know a tenth of it and program the rest by hand, slowly, in the application. This chapter goes through all the important parts on one small set of data.

All examples run. You can put them together in one file, or type them into `sqlite3`.

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT NOT NULL, city TEXT);
CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
                    day TEXT NOT NULL, amount INTEGER NOT NULL);
INSERT INTO customers VALUES (1,'Ada','London'),(2,'Bob','Paris'),(3,'Cleo','Paris'),(4,'Dan',NULL);
INSERT INTO orders VALUES (1,1,'2026-01-03',50),(2,1,'2026-01-20',70),(3,2,'2026-01-21',20),
                          (4,3,'2026-02-02',90),(5,1,'2026-02-10',30),(6,3,'2026-02-11',10);
""")

def show(title, sql):
    print(f"-- {title}")
    for row in db.execute(sql): print("  ", *row)

show("filter and sort", """
    SELECT day, amount FROM orders WHERE amount >= 50 ORDER BY amount DESC LIMIT 2""")

show("join", """
    SELECT c.name, o.amount FROM orders o JOIN customers c ON c.id = o.customer_id
    WHERE c.city = 'Paris' ORDER BY o.id""")

show("group", """
    SELECT c.name, COUNT(*), SUM(o.amount) AS total
    FROM orders o JOIN customers c ON c.id = o.customer_id
    GROUP BY c.id HAVING total > 50 ORDER BY total DESC""")

show("left join: also those without orders", """
    SELECT c.name, COUNT(o.id) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id
    GROUP BY c.id ORDER BY c.id""")

show("who never ordered", """
    SELECT name FROM customers c
    WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id)""")

show("named steps", """
    WITH monthly AS (SELECT substr(day,1,7) AS month, SUM(amount) AS total
                     FROM orders GROUP BY month)
    SELECT month, total, (total * 100 / (SELECT SUM(total) FROM monthly)) || '%' FROM monthly""")

show("running total and rank, with every row kept", """
    SELECT c.name, o.day, o.amount,
           SUM(o.amount) OVER (PARTITION BY c.id ORDER BY o.day) AS so_far,
           RANK()        OVER (ORDER BY o.amount DESC)           AS place
    FROM orders o JOIN customers c ON c.id = o.customer_id ORDER BY o.id""")

show("latest order of each customer", """
    SELECT name, day, amount FROM (
        SELECT c.name, o.*, ROW_NUMBER() OVER (PARTITION BY c.id ORDER BY o.day DESC) AS n
        FROM orders o JOIN customers c ON c.id = o.customer_id)
    WHERE n = 1 ORDER BY name""")

show("recursion", """
    WITH RECURSIVE days(d) AS (SELECT '2026-02-08' UNION ALL
                               SELECT date(d,'+1 day') FROM days WHERE d < '2026-02-11')
    SELECT d, COALESCE(SUM(amount), 0) FROM days LEFT JOIN orders ON day = d GROUP BY d""")
```

```output
-- filter and sort
   2026-02-02 90
   2026-01-20 70
-- join
   Bob 20
   Cleo 90
   Cleo 10
-- group
   Ada 3 150
   Cleo 2 100
-- left join: also those without orders
   Ada 3
   Bob 1
   Cleo 2
   Dan 0
-- who never ordered
   Dan
-- named steps
   2026-01 140 51%
   2026-02 130 48%
-- running total and rank, with every row kept
   Ada 2026-01-03 50 50 3
   Ada 2026-01-20 70 120 2
   Bob 2026-01-21 20 20 5
   Cleo 2026-02-02 90 90 1
   Ada 2026-02-10 30 150 4
   Cleo 2026-02-11 10 100 6
-- latest order of each customer
   Ada 2026-02-10 30
   Bob 2026-01-21 20
   Cleo 2026-02-11 10
-- recursion
   2026-02-08 0
   2026-02-09 0
   2026-02-10 30
   2026-02-11 10
```

## In which order it is evaluated

You write `SELECT` first, and it is done nearly last:

```text
FROM/JOIN -> WHERE -> GROUP BY -> HAVING -> SELECT -> DISTINCT -> ORDER BY -> LIMIT
```

This explains many error messages. `WHERE` cannot use a sum, because groups do not exist yet at that point (that is what `HAVING` is for). Many databases do not know a name given in `SELECT` within `WHERE`.

Without `ORDER BY` there is **no** order. It often looks like it, until the day it changes.

## Joins

- `INNER JOIN`: only rows with a partner on both sides.
- `LEFT JOIN`: all from the left, with NULLs on the right where there is no partner.
- `FULL JOIN`: keeps all rows from both sides.

Two traps. A condition on the right table in `WHERE` turns a `LEFT JOIN` back into an inner one, since `NULL` does not fulfil it. It belongs in `ON`. And: joining *two* n-sides to the same row multiplies them. A customer with 3 orders and 2 addresses gives 6 rows, and the sum is wrong. So group before you join.

## Window functions

`GROUP BY` makes one row out of many. A **window function** computes across many rows and *keeps* each. `PARTITION BY` says which rows belong together, and `ORDER BY` in what order. Running totals, ranks, comparison with the row before (`LAG`), moving averages, "the newest per group": things for which otherwise you write loops.

If you learn only one thing in this chapter, learn this.

## Changing data

```sql
INSERT INTO stock(item, count) VALUES ('tea', 5)
ON CONFLICT(item) DO UPDATE SET count = count + excluded.count;    -- "upsert"

UPDATE orders SET amount = amount * 0.9 WHERE day < '2026-01-15';

DELETE FROM orders WHERE id = 6 RETURNING amount;
```

`UPDATE` and `DELETE` without `WHERE` hit *all* rows. Habit: write it as a `SELECT` first, look, and then change it. And begin a transaction, so that `ROLLBACK` is possible.

## Common mistakes

- **N+1 queries**: a loop fetches the customer for each of 100 orders. 101 round trips instead of one join. ORMs do this unnoticed. Watch the number of queries per page.
- **`SELECT *`** in programs: more data than needed, and it breaks if a column is added.
- **`OFFSET 100000`** for paging: the database reads 100,000 rows and throws them away. It is better to write `WHERE id > last_seen ORDER BY id LIMIT 50` (**keyset pagination**).
- **Money as a floating-point number.** Take whole cents, or `NUMERIC`.
- **Time without a zone.** In PostgreSQL, take `timestamptz`.

## Jargon you can now read

| Term | Meaning |
|---|---|
| DDL, DML | Statements for structure; for data |
| CTE | `WITH name AS (...)`: a named step |
| Correlated subquery | One that refers to the outer row |
| Aggregate | `SUM`, `COUNT`, `MAX` ... |
| Window function | Computing over neighbouring rows without combining them |
| Upsert | Insert, or change if it exists |
| View, materialised view | Stored query; one with a stored result |
| Prepared statement | Query with places for parameters |
| Stored procedure, trigger | Code in the database; runs on changes |

## Exercises

1. For each city: the number of customers and the total of all orders, including cities without orders.
2. For each order: the difference from the previous one by the same customer (`LAG`).
3. Which customers ordered in January but not in February?
4. The three largest orders *per city*.

<details><summary>Answers</summary>

1. `SELECT city, COUNT(DISTINCT c.id), COALESCE(SUM(amount),0) FROM customers c LEFT JOIN orders o ON o.customer_id=c.id GROUP BY city`. `DISTINCT` is needed, because the join multiplies customers.
2. `amount - LAG(amount) OVER (PARTITION BY customer_id ORDER BY day)`.
3. `SELECT customer_id FROM orders WHERE day LIKE '2026-01%' EXCEPT SELECT customer_id FROM orders WHERE day LIKE '2026-02%'`. That is Bob.
4. `ROW_NUMBER() OVER (PARTITION BY city ORDER BY amount DESC)` in an inner query, `WHERE n <= 3` outside.

</details>

## Going deeper

- *use-the-index-luke.com*, Markus Winand. Free. Also his modern-sql.com.
- pgexercises.com and the "SQL Murder Mystery" for practice.
- *SQL Antipatterns*, Bill Karwin.
