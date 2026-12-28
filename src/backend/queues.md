# Background work and event-driven systems

"Your export is being created. We will send you an e-mail." Behind this sentence is an architecture: the work is separated from the request. This chapter builds a dependable job queue and then looks at systems that consist entirely of events.

## Why separate?

- **The user need not wait.**
- **Peaks** are smoothed: 10,000 orders within a minute, worked through in ten.
- **Failures are contained**: if the mail service is down, the job waits and is repeated, and the order is safe.
- **Its own scaling**: many workers for videos, few for mails.

The price: "later" is harder to program than "now". The user wants to know the status. And errors happen when nobody is looking.

## A job queue in the database

For most applications, the best choice. Job and data are in *one* transaction, so no outbox is needed.

```python
import sqlite3
db = sqlite3.connect(":memory:", isolation_level=None)
db.execute("""CREATE TABLE jobs(id INTEGER PRIMARY KEY, kind TEXT, attempts INT DEFAULT 0,
              run_at INT DEFAULT 0, locked_until INT DEFAULT 0, state TEXT DEFAULT 'open')""")

def take(now):                                          # one statement: atomic
    return db.execute("""UPDATE jobs SET locked_until = ? + 30, attempts = attempts + 1
        WHERE id = (SELECT id FROM jobs WHERE state = 'open' AND run_at <= ? AND locked_until <= ?
                    ORDER BY run_at, id LIMIT 1) RETURNING id, kind, attempts""", (now, now, now)).fetchone()

def finish(id, ok, attempts, now):
    if ok: db.execute("UPDATE jobs SET state = 'done' WHERE id = ?", (id,))
    elif attempts >= 3: db.execute("UPDATE jobs SET state = 'dead' WHERE id = ?", (id,))
    else: db.execute("UPDATE jobs SET run_at = ?, locked_until = 0 WHERE id = ?", (now + 10 * 2**attempts, id))

db.executemany("INSERT INTO jobs(kind) VALUES (?)", [("mail",), ("broken",), ("crash",)])
now = 0
while db.execute("SELECT 1 FROM jobs WHERE state = 'open'").fetchone():
    job = take(now)
    if not job: now += 10; continue
    id, kind, attempts = job
    print(f"t={now:>3} {kind:<7} attempt {attempts}")
    if kind == "crash" and attempts == 1: continue       # worker dies: never calls finish
    finish(id, kind != "broken", attempts, now)
print(db.execute("SELECT kind, state FROM jobs").fetchall())
```

```output
t=  0 mail    attempt 1
t=  0 broken  attempt 1
t=  0 crash   attempt 1
t= 20 broken  attempt 2
t= 30 crash   attempt 2
t= 60 broken  attempt 3
[('mail', 'done'), ('broken', 'dead'), ('crash', 'done')]
```

Everything important is there: **lease** (`locked_until`: if a worker dies, the job becomes free again), **backoff**, a limit on attempts, and a **dead** state that somebody has to look at. In PostgreSQL, a worker takes a job with `FOR UPDATE SKIP LOCKED`.

The rule when you write the job: **assume that it runs twice.** The lease may expire while the first worker is still working.

## Good jobs

- Make jobs **small**, so that they can be restarted. "Send 100,000 mails" is not one job. It is one that creates 100,000.
- **Pass IDs, not data**: load the current state when running. (Except when the state *of that time* matters.)
- Give each job a **time limit**.
- **Fairness**: one customer with a million jobs must not block all others. Queues per customer, taken in turn.
- **Priorities**: few, in separate queues with their own workers.

What to watch: the **age of the oldest waiting job** (better than the number), error rate, number of dead ones.

## Commands and events

- **Command**: "send mail 17". Addressed to one, may be refused.
- **Event**: "order 17 was paid". It is a fact about the past. The sender does not know who is listening.

With events, you can add new receivers without touching the sender. That is their charm. And their danger: *nobody* can say any more what all happens when an order is paid. The process exists only in the heads. Follow with trace IDs, keep a catalogue of events, and use orchestration where the *process* is the matter.

How much goes into the event?

- **Notification**: "order 17 changed". The receiver asks. Small, always up to date, but a coupling, and a rush of requests.
- **State transfer**: everything is in it. Independent, but larger, and possibly outdated.

## Traps

- **Order**: "deleted" before "created". Version numbers, and ignore older ones.
- **Loops**: A reacts to B, B reacts to A.
- **Errors far away**: the sender believes everything is fine. So the receiver must be monitored.
- **Eventually consistent for the user**: "I have paid, but it says open". Show intermediate states.
- **Replay**: if you run old events through again, no mails should be sent.

## Notifying the user

Polling with 202 and a status address; SSE or WebSocket; or a mail. For long work: progress and an option to cancel.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Job, task, worker | Task and who carries it out |
| Lease, visibility timeout | Reservation for a limited time |
| Dead letter queue | For the hopeless ones |
| Fire and forget | Send, and do not care |
| Command / event | Request / fact |
| Event-driven architecture | Parts react to events |
| Pub/sub | Publish and subscribe |
| Event storming | Finding the events of a domain together with sticky notes |
| At-least-once + idempotent | The practical "exactly once" |

## Exercises

1. A job sends a mail and then marks itself as done. It crashes in between. What does the user experience? What can you do?
2. The lease is 30 s, and a job sometimes takes 45 s. What happens, and what are two solutions?
3. Events or a direct call: (a) check whether the credit card is covered, (b) update the search index, (c) reserve the last item in stock?

<details><summary>Answers</summary>

1. Two mails. Give the mail service an idempotency key, if it supports one. Otherwise accept it, as twice is better than never.
2. A second worker starts it in parallel. Renew the lease regularly (heartbeat), or divide the job. And idempotency anyway.
3. (a) Call: the answer is needed now. (b) Event. (c) Call, or in the same transaction.

</details>

## Going deeper

- *Enterprise Integration Patterns*, Hohpe and Woolf: the vocabulary of the field.
- "What do you mean by 'Event-Driven'?", Martin Fowler.
- Source code of small job queues: River (Go), Oban (Elixir), GoodJob (Ruby).
