# Designing APIs

An API is a promise to people you do not know. Code behind it you can rewrite tomorrow. The API itself you will have to keep up for years. So it deserves more thought than anything else.

## REST: things, not actions

**Resources** (nouns) have addresses. The HTTP methods are the verbs.

```text
GET    /orders?status=open       list
POST   /orders                   create           -> 201 + Location
GET    /orders/17                one
PATCH  /orders/17                change in part
DELETE /orders/17                delete           -> 204
GET    /orders/17/lines          what belongs to it
POST   /orders/17/cancel         an action that does not fit: allowed!
```

Roy Fielding's REST (2000) means more: links in the answers that show what is possible next, cacheability, uniformity. In practice, "REST" nearly always means "JSON over HTTP with sensible addresses".

Consistency counts more than the "right" way. Decide once: plural, `snake_case` or `camelCase`, times as ISO 8601 with a zone, money as whole cents *with currency*, IDs as strings.

## Pagination

Never return an unlimited list. `?page=7` is simple, but slow at large depth, and shifts if something is inserted meanwhile. A **cursor** is better: "after this entry". Encode it opaquely, so that nobody builds on its form.

## Errors

A program *and* a human have to understand them:

```text
HTTP/1.1 422 Unprocessable Content
Content-Type: application/problem+json

{ "type": "https://api.example/errors/validation",
  "title": "Invalid order",
  "errors": [{"field": "lines[0].count", "code": "too_small", "message": "must be at least 1"}],
  "trace_id": "4bf92f35" }
```

Fixed `code`s for programs, text for people, a trace ID for support. All errors at once, and not one per attempt. And never 200 with `"success": false`.

## Idempotency

The client sends an `Idempotency-Key` with each POST. The server remembers key and answer:

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE seen(key TEXT PRIMARY KEY, request TEXT, response TEXT)")
db.execute("CREATE TABLE payments(id INTEGER PRIMARY KEY, amount INT)")

def pay(key, amount):
    with db:                                              # one transaction for everything
        old = db.execute("SELECT request, response FROM seen WHERE key = ?", (key,)).fetchone()
        if old:
            return old[1] if old[0] == str(amount) else "422 key was used for another request"
        id = db.execute("INSERT INTO payments(amount) VALUES (?)", (amount,)).lastrowid
        answer = f"201 payment {id}"
        db.execute("INSERT INTO seen VALUES (?,?,?)", (key, str(amount), answer))
        return answer

print(pay("k1", 50), "|", pay("k1", 50), "|", pay("k1", 99), "|", pay("k2", 50))
print(db.execute("SELECT COUNT(*) FROM payments").fetchone()[0], "payments")
```

```output
201 payment 1 | 201 payment 1 | 422 key was used for another request | 201 payment 2
2 payments
```

Two at the same time? The primary key on `key` makes one of them fail, and that one tries again.

More on this, including retries and what happens in a crash between two systems, in [idempotency](idempotency.md).

## Uploading files

The simple way: a form with `multipart/form-data`, through your server. For profile pictures that's fine. For a 2 GB video it occupies your server for an hour, and a dropped connection begins at zero. So let the file go *around* you:

```text
1. client → server   "I want to upload a video, 2 GB, video/mp4"
2. server → client   a presigned URL: may write exactly this object, for 15 minutes
3. client → storage  PUT, in parts of 10 MB; only failed parts again
4. storage → queue   "object is there"
5. worker            check, scan, convert; then set status to "ready"
```

A **presigned URL** contains a signature by your server. The storage checks it without asking you. Downloads work the same way.

What's forgotten: size limit *in the signature*. Don't believe the file name or stated type, look at the first bytes. A checksum. Serve foreign files from another domain, so that an uploaded HTML page can't act in your name. And uploads that nobody finishes: a rule that deletes them after a day.

## Changing without breaking

**Compatible**: new endpoints, new *optional* fields in requests, new fields in answers.
**Breaking**: removing or renaming something, making something mandatory, changing a type *or the meaning*, new values in an enumeration (for clients that don't expect them).

**Hyrum's law**: "With a sufficient number of users, every observable behaviour will be depended on by somebody." Even the order of a list you never promised.

**Postel's rule**, "be liberal in what you accept", is disputed today: tolerance leads to everyone doing it slightly wrong, and you must support it for ever. Better strict from the first day.

If it must be: versions. `/v2/` in the path is the simplest. Stripe uses dates: each customer remains on the version of their start, and small converters translate. Announce the end long in advance (`Deprecation`, `Sunset` headers), and *measure* who is still using the old one.

## GraphQL

One endpoint, and the client says exactly which fields it wants:

```text
query { order(id: 17) { total  customer { name }  lines { item { title } count } } }
```

Good for many different clients that need different selections. The price: caching by URL does not work; N+1 lies in ambush (**dataloader** collects requests); one query can be arbitrarily expensive (limit depth and cost); authorisation for each field.

## RPC

gRPC or tRPC between your own services: types and generated code. The question is not "REST or RPC, which is better?", but who the users are. See the chapter on real-time protocols.

## Describe it

An **OpenAPI** file describes endpoints and types in machine-readable form. From it come documentation, clients in many languages, and tests that the server really keeps to it. Either write it first (**contract first**), or generate it from the code. But not by hand *beside* the code: that will be wrong after a month.

## Rate limits

Protect yourself against mistakes by others. The **token bucket**: a bucket holds up to B tokens, and R flow in per second. Each request takes one. It allows short peaks and limits the average.

```rust
struct Bucket { tokens: f64, last: f64, rate: f64, size: f64 }
impl Bucket {
    fn allow(&mut self, now: f64) -> bool {
        self.tokens = (self.tokens + (now - self.last) * self.rate).min(self.size);
        self.last = now;
        if self.tokens >= 1.0 { self.tokens -= 1.0; true } else { false }
    }
}

fn main() {
    let mut b = Bucket { tokens: 3.0, last: 0.0, rate: 1.0, size: 3.0 };
    for t in [0.0, 0.1, 0.2, 0.3, 0.4, 2.5, 2.6, 2.7] {
        println!("t={t}: {}", if b.allow(t) { "200" } else { "429, retry later" });
    }
}
```

```output
t=0: 200
t=0.1: 200
t=0.2: 200
t=0.3: 429, retry later
t=0.4: 429, retry later
t=2.5: 200
t=2.6: 200
t=2.7: 429, retry later
```

Answer with 429 and `Retry-After`. Say in the headers how much is left.

## Webhooks

If you offer them: sign (HMAC over the body *and* a timestamp), repeat with backoff for days, give each event an ID, promise no order, and offer a list for fetching missed ones.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Resource, endpoint | Thing with an address; the address |
| HATEOAS | Links in answers as a guide |
| Cursor pagination | "After this entry" |
| Breaking change | A change that breaks clients |
| Hyrum's law | Everything visible is relied upon |
| Contract first, OpenAPI | Description first; format for it |
| Over-/underfetching | Too much; too little per request |
| Token / leaky bucket, sliding window | Ways of limiting |
| SDK | Ready-made client library |
| Presigned URL | Signed, short-lived permission for one object |
| Multipart upload | In parts that can be repeated |

## Exercises

1. Improve: `POST /getUserOrders {"userId": 5}` answers `200 {"error": "not found"}`.
2. You want to turn `name` into `first_name` and `last_name`. How, without breaking?
3. Which status: (a) wrong JSON, (b) name already taken, (c) report is being created, (d) too large an upload?

<details><summary>Answers</summary>

1. `GET /users/5/orders`, and 404 with a problem object. (An existing user without orders: 200 and an empty list.)
2. Return both new ones *in addition*, accept both forms, mark `name` as outdated, measure its use, remove it in v2.
3. 400, 409, 202, 413.

</details>

## Going deeper

- "Zalando RESTful API Guidelines" and "Google API Improvement Proposals" (aip.dev).
- The API documentation of Stripe: the model for many.
- *The Design of Web APIs*, Arnaud Lauret.
