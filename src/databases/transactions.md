# Transactions and isolation

You transfer 100 from A to B: subtract here, add there. What if the power fails in between? What if somebody computes the total at that very moment? **Transactions** are the answer: a group of steps that counts as *one*.

## ACID

- **Atomicity**: either everything happens, or nothing. If something goes wrong, everything is undone.
- **Consistency**: constraints hold before and after.
- **Isolation**: transactions running at the same time do not disturb each other. *Ideally.*
- **Durability**: what is confirmed survives a crash.

```python
import sqlite3
db = sqlite3.connect(":memory:", isolation_level=None)
db.execute("CREATE TABLE account(name TEXT PRIMARY KEY, balance INT CHECK (balance >= 0))")
db.execute("INSERT INTO account VALUES ('A', 80), ('B', 0)")

def transfer(amount):
    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute("UPDATE account SET balance = balance + ? WHERE name = 'B'", (amount,))
        db.execute("UPDATE account SET balance = balance - ? WHERE name = 'A'", (amount,))
        db.execute("COMMIT")
        return "done"
    except sqlite3.IntegrityError as error:
        db.execute("ROLLBACK")
        return f"undone ({error})"

for amount in (50, 100):
    print(amount, transfer(amount), db.execute("SELECT * FROM account").fetchall())
```

```output
50 done [('A', 30), ('B', 50)]
100 undone (CHECK constraint failed: balance >= 0) [('A', 30), ('B', 50)]
```

In the second attempt, B already had the money, and it was taken back.

## What can go wrong at the same time

If everything ran in sequence, there would be no problem, and no speed either. So databases allow overlap. Then there are **anomalies**:

| Name | What happens |
|---|---|
| Dirty read | You read something that is undone afterwards |
| Non-repeatable read | You read the same row twice and get two values |
| Phantom | The same search finds new rows the second time |
| Lost update | Both read 10, both write 11. One change is lost |
| Read skew | You see A before and B after the transfer |
| Write skew | Both check a common condition, and both change *different* rows |

**Lost update** is the most frequent one in ordinary programs: read, compute in the application, write back. Solutions:

1. Let the database compute: `SET count = count + 1`.
2. Lock the row with `SELECT ... FOR UPDATE`.
3. Check: `UPDATE ... WHERE id = 5 AND version = 7`. Zero rows changed? Someone was faster, so do it again (**optimistic locking**).

**Write skew** is the trickiest. At least one doctor must be on call. Alice and Bob both are. Both sign off at the same moment, each check sees "two are there, fine", each changes only their own row. Nobody is on call.

## Isolation levels

| Level | Prevents |
|---|---|
| Read uncommitted | nearly nothing |
| **Read committed** | dirty reads. Default in PostgreSQL, Oracle, SQL Server |
| Repeatable read / **snapshot** | in addition non-repeatable reads, read skew. Default in MySQL (with its own peculiarities) |
| **Serializable** | everything: the result is as if they had run in *some* order one after another |

The names are treacherous: the standard is imprecise, and each system understands something slightly different. "Repeatable read" in PostgreSQL detects lost updates, in MySQL it does not. Read the documentation of *your* database.

A sensible policy: `SERIALIZABLE` where money or rights are concerned, with a **retry loop**, because the database may abort a transaction with a serialisation error at any time. Otherwise the default level, with explicit locks at the places where you read and then write.

## How it is built: locks

**Two-phase locking** (2PL): readers take a shared lock, writers an exclusive one. Take all that is needed, and release only at the end. This gives serializable, but readers block writers. And **deadlocks** are possible: T1 has A and wants B, T2 has B and wants A. The database finds the cycle in the waiting graph and aborts one. Avoidance: always take locks in the same order.

## How it is built: MVCC

**Multi-version concurrency control**: a change creates a *new version* of the row and leaves the old. Each transaction sees the state at its beginning, a **snapshot**. **Readers never block writers, and the reverse.**

Each version carries: created by transaction x, deleted by transaction y.

```python
versions = []                     # (key, value, created_by, deleted_by)
committed, next_id = set(), 1

class Tx:
    def __init__(self):
        global next_id
        self.id, self.snapshot = next_id, set(committed); next_id += 1
    def sees(self, tx): return tx == self.id or tx in self.snapshot
    def read(self, key):
        for k, v, made, gone in versions:
            if k == key and self.sees(made) and not (gone and self.sees(gone)): return v
    def write(self, key, value):
        for i, (k, v, made, gone) in enumerate(versions):
            if k == key and self.sees(made) and not (gone and self.sees(gone)):
                if gone or made not in self.snapshot | {self.id}: raise RuntimeError("conflict")
                versions[i] = (k, v, made, self.id)
        versions.append((key, value, self.id, None))
    def commit(self): committed.add(self.id)

t = Tx(); t.write("x", 1); t.commit()
reader, writer = Tx(), Tx()
writer.write("x", 2); writer.commit()
print("old reader sees", reader.read("x"), "- new reader sees", Tx().read("x"))
print(versions)
try: reader.write("x", 3)
except RuntimeError as e: print("old reader writes:", e)
```

```output
old reader sees 1 - new reader sees 2
[('x', 1, 1, 3), ('x', 2, 3, None)]
old reader writes: conflict
```

The last line shows how a snapshot prevents the lost update: **first committer wins**.

The price: old versions must be cleared away. PostgreSQL has **VACUUM** for this. A transaction left open for hours prevents the cleaning, and the table swells. So: **keep transactions short**, and never call another service inside one.

**Serializable snapshot isolation** (SSI) in PostgreSQL watches in addition who has read what, and aborts when a dangerous pattern arises. This also prevents write skew, without locks for reading.

## Practical rules

- Check the constraint in the database if you can (`UNIQUE`, `CHECK`, `EXCLUDE`).
- Do you send an e-mail inside a transaction? If it is rolled back, the mail has been sent nevertheless. Write "send mail" into a table in the same transaction, and have a worker send it (**outbox**).
- A job queue in PostgreSQL uses `SELECT ... FOR UPDATE SKIP LOCKED LIMIT 1`. Several workers fetch jobs without getting in each other's way.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Commit, rollback | Make valid, undo |
| Serializable | Equal to some sequence one after another |
| Snapshot isolation | Everyone sees the state of their beginning |
| 2PL, MVCC | Locks; versions |
| Pessimistic / optimistic | Lock beforehand / check afterwards |
| Row lock, gap lock, advisory lock | On a row; on a gap in the index; self-defined |
| Savepoint | Partial undo within a transaction |
| Long-running transaction | Prevents cleaning; often the cause of trouble |

## Exercises

1. Two people book the last seat at the same time: `SELECT` whether free, then `INSERT`. How do you prevent it, in three ways?
2. Which anomaly is it: a report adds up all accounts while a transfer is running, and the total is wrong by 100?
3. Solve the doctors' problem without `SERIALIZABLE`.

<details><summary>Answers</summary>

1. Unique constraint on `(event, seat)`. `SELECT ... FOR UPDATE` on the event's row. `SERIALIZABLE` with retry. The first is the best.
2. Read skew. A snapshot solves it.
3. Lock something common: `SELECT ... FROM shifts WHERE day = X FOR UPDATE` on *all* doctors of that day, or a row for the shift itself.

</details>

## Going deeper

- *Designing Data-Intensive Applications*, chapter 7.
- Hermitage (GitHub): which database prevents what at which level.
- "A Critique of ANSI SQL Isolation Levels", Berenson et al.
