# Idempotent APIs, retries and webhooks

Ada presses "Pay". The request reaches the server, the card is charged, and then the train enters a tunnel. Ada sees an error and presses again. Has she paid twice?

That's not a rare accident. On any network, "no answer" can mean *not arrived*, *failed*, or *done, but the answer was lost*, and the client **cannot tell which**. So it has to be allowed to ask again without causing damage.

**Idempotent**: doing it several times has the same effect as doing it once. (Pronounced "eye-dem-POH-tent".) A lift button is. A light switch isn't.

## What already is, and what isn't

| Operation | Idempotent? |
|---|---|
| `GET /orders/7` | yes, changes nothing |
| `PUT /orders/7 {status: "paid"}` | yes: "set to" |
| `DELETE /orders/7` | yes: afterwards gone, either way (the second answer may be 404; what counts is the *effect*) |
| `POST /orders` | **no**: each creates one |
| `balance = balance - 10` | **no** |
| `balance = 90` | yes, but wrong if somebody else has changed it in between |

The first remedy is therefore to phrase it differently: "set to" rather than "add"; and let the *client* choose the number: `PUT /orders/<uuid>`. The second time, the order already exists.

## The idempotency key

If that's not possible (payments, sending mails), the client gives each *intention* a random key and sends the same one with every attempt:

```http
POST /payments
Idempotency-Key: 4f7c0a1e-…
```

The server remembers: key → result. Known? Then return the stored answer, and do nothing.

It sounds like five lines. Here are the four places where it goes wrong:

```python
import sqlite3, hashlib, json

db = sqlite3.connect(":memory:", isolation_level=None)
db.executescript("""
  CREATE TABLE accounts (name TEXT PRIMARY KEY, cents INTEGER);
  INSERT INTO accounts VALUES ('ada', 10000);
  CREATE TABLE requests (user TEXT, key TEXT, body_hash TEXT, status INTEGER, answer TEXT, PRIMARY KEY (user, key));
""")

def pay(user, key, body, crash=False):
    h = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    db.execute("BEGIN IMMEDIATE")
    try:
        new = db.execute("INSERT INTO requests VALUES (?, ?, ?, NULL, NULL) ON CONFLICT DO NOTHING", (user, key, h)).rowcount
        if not new:                                              # 1. the database decides who was first, not a SELECT before it
            old_hash, status, answer = db.execute("SELECT body_hash, status, answer FROM requests WHERE user = ? AND key = ?", (user, key)).fetchone()
            db.execute("COMMIT")
            if old_hash != h: return 422, "key was used for something else"      # 2. same key, other content
            return status, answer + " (stored answer)"
        db.execute("UPDATE accounts SET cents = cents - ? WHERE name = ?", (body["cents"], user))
        if crash: raise RuntimeError("power cut")
        answer = f"paid {body['cents']}"
        db.execute("UPDATE requests SET status = 201, answer = ? WHERE user = ? AND key = ?", (answer, user, key))
        db.execute("COMMIT")                                     # 3. key and effect in the SAME transaction
        return 201, answer
    except Exception:
        db.execute("ROLLBACK")                                   # 4. nothing remains, so trying again is really possible
        raise

balance = lambda: db.execute("SELECT cents FROM accounts").fetchone()[0]
try: pay("ada", "k1", {"cents": 1000}, crash=True)
except RuntimeError as e: print("attempt 1:", e, "| balance", balance())
for n in (2, 3): print(f"attempt {n}:", pay("ada", "k1", {"cents": 1000}), "| balance", balance())
print("other content:", pay("ada", "k1", {"cents": 9999}))
print("new intention:", pay("ada", "k2", {"cents": 500}), "| balance", balance())
```

```output
attempt 1: power cut | balance 10000
attempt 2: (201, 'paid 1000') | balance 9000
attempt 3: (201, 'paid 1000 (stored answer)') | balance 9000
other content: (422, 'key was used for something else')
new intention: (201, 'paid 500') | balance 8500
```

1. **Race**: two attempts at the same time. "First look, then write" lets both through. A unique constraint doesn't.
2. **Same key, other content**: a bug in the client. Report it, don't silently answer with something old.
3. **Key and effect belong into one transaction.** Otherwise it crashes exactly in between.
4. **Which errors do you store?** A final "no" (card blocked): yes. A temporary error: no, or else a retry will never succeed.

Keep keys for 24 hours to a few days, *per user*, or else somebody can fetch others' answers by guessing.

## If an outside system is involved

The database transaction does not include the bank. So a state machine, stored *before* each step:

```text
created -> charging (key K sent to the bank) -> charged -> confirmed
```

What if the program crashes during `charging`? On restart, ask the bank *with the same key K*. If the bank has no idempotency keys, ask "is there a payment with my reference?" *before* you repeat. If it offers neither, there's no safe way, and a person has to look at it. Say so honestly in the design.

And at the end of the day comes the **reconciliation**. Compare your list with the bank's. Every serious payment system does it, because everything else has gaps.

## Who repeats, and how?

- Only when it makes sense: timeouts, 429, 502, 503, 504. Do not repeat after a 400 or 401.
- **Exponential backoff with jitter**: 1, 2, 4, 8 s, each randomly scattered. Without scattering, everybody comes back at the same moment.
- Respect `Retry-After`.
- Set a **limit**, and repeat in *one* layer only. Three layers with three attempts each make 27 requests.
- The key is created when the *user presses the button*, not in the function that sends. Otherwise each attempt gets a new one, a very frequent error.

And in the interface: disable the button after the first click. This is politeness, not protection.

## Queues and consumers

Queues deliver *at least once*. So every consumer needs the same thing, called **inbox** there: message number into a table with a unique key, in the same transaction as the effect. Together with the **outbox** when sending (→ [distributed transactions](../distributed/transactions.md)), you get exactly-once *effect*.

## Webhooks

A **webhook** is a reversed API: *they* call *you* when something happens. ("Payment received.") All of the above comes together:

**Receiving:**

1. **Check the signature** over the raw bytes, not over JSON that has been parsed and written again.
2. Check the **time stamp**, against replaying recorded ones.
3. Store it, answer `200` *immediately*, process later. They wait only a few seconds.
4. Expect **duplicates** (event number, inbox) and the **wrong order** ("paid" before "created"). If in doubt, treat the event only as a hint, and fetch the current state through the API.
5. Regularly ask for missed ones, since webhooks get lost.

```python
import hmac, hashlib, json

SECRET, seen = b"shared once by hand", set()
def signature(t, raw): return hmac.new(SECRET, f"{t}.".encode() + raw, hashlib.sha256).hexdigest()
def receive(raw, t, sig, now):
    if not hmac.compare_digest(sig, signature(t, raw)): return 400, "forged"
    if abs(now - t) > 300: return 400, "too old"
    event = json.loads(raw)["id"]                       # only now, and only from what was signed
    if event in seen: return 200, "already known"
    seen.add(event)
    return 200, "stored, will be processed"

raw = b'{"id": "evt_1", "type": "payment.succeeded", "amount": 1000}'
sig = signature(1000, raw)
print(receive(raw, 1000, sig, now=1002))
print(receive(raw, 1000, sig, now=1060))
print(receive(raw.replace(b"1000", b"9000"), 1000, sig, now=1002))
print(receive(raw, 1000, sig, now=9000))
```

```output
(200, 'stored, will be processed')
(200, 'already known')
(400, 'forged')
(400, 'too old')
```

The event number must lie *inside* the signed part. If it came separately, a recorded message could be sent again under a new number, and it would count as new.

**Sending:** sign, retry over hours with growing gaps, one queue per customer (a dead one mustn't hold up the others), a list of past deliveries with a "send again" button. And never call internal addresses that a customer has entered (**SSRF**).

## Jargon you can now read

| Term | Meaning |
|---|---|
| Idempotent | Several times = once |
| Idempotency key | Number of an intention |
| At least once, at most once | Perhaps twice; perhaps not at all |
| Deduplication, inbox | Recognising repeats; table for it |
| Backoff, jitter | Growing pauses; random scatter |
| Retry storm | Everyone repeats at once and makes it worse |
| Reconciliation | Comparing two lists at the end |
| Webhook, callback | They call you |
| Replay attack | Sending something recorded again |
| Poison message | Fails for ever; belongs in the dead-letter queue |

## Exercises

1. Which are idempotent: "mark as read", "send reminder", "raise the limit by 100", "delete the oldest entry"? Rephrase the others.
2. A colleague stores the key *after* the payment in a second transaction. Construct the sequence in which Ada pays twice.
3. An order service calls a warehouse and a payment provider. Draw the states so that it can crash at any point.

<details><summary>Answers</summary>

1. The first only. "Send reminder no. 3 for invoice 7 (unless sent)"; "set the limit to 600 (if it is 500)"; "delete entry 812".
2. Payment done → crash → key was never stored → second attempt sees an unknown key → pays again.

</details>

## Going deeper

- "Designing robust and predictable APIs with idempotency", Brandur Leach (Stripe).
- "Implementing Stripe-like Idempotency Keys in Postgres", Brandur Leach.
- "You Cannot Have Exactly-Once Delivery", Tyler Treat.
- "Making retries safe with idempotent APIs" (Amazon Builders' Library).
