# System design: a method

"Design Twitter." In interviews this is a question for 45 minutes, and in the job one for years. Both need the same way of thinking. This chapter gives you a sequence of steps, and applies it to a small example.

There is no right answer, only **trade-offs**. A good design is one whose reasons you can name.

## The steps

**1. Understand the task.** What must it do (3–5 functions)? What should it expressly *not* do? Who uses it, and how many are they? Do they mostly read or write? How current must the data be, how available the system, and how fast? What must *never* happen?

**2. Estimate.** Requests per second, storage per year, bandwidth. Is it one machine or a thousand? This decides everything that follows.

**3. API.** Three to five calls. This makes the task concrete.

**4. Data model.** What is stored, and which *questions* are asked of it? From that follows the kind of storage and the key.

**5. The simplest design that works.** Boxes and arrows. Follow one read and one write request through it.

**6. Find the weak spot and go deep.** What breaks at ten times the load? What if this box fails? One or two places in detail, not everything superficially.

**7. Operation.** What do you monitor? How do you roll it out? What does it cost?

## Example: a URL shortener

**Task.** Long address → short; calling the short one redirects. Links do not expire. Count clicks, roughly.
Not: accounts, editing.

**Estimate.** 10 million new links per month = 4/s. Reading 100:1 = 400/s, peak 2000/s. Storage: 10M × 12 × 500 bytes = 60 GB a year. **Fits on one machine**, for years.

**API.**

```text
POST /links {"url": "https://..."}  -> 201 {"short": "https://s.ex/aZ3kP9q"}
GET  /aZ3kP9q                       -> 302 Location: https://...
```

301 or 302? With 301, browsers remember it for ever: less load, but no counting and no blocking of malicious links. So 302.

**The core: how do short codes arise?**

| Way | Advantage | Disadvantage |
|---|---|---|
| Hash of the URL, cut off | same URL, same code | collisions must be checked |
| Counter in base 62 | short, never a collision | guessable: everyone can go through all links |
| Random | not guessable | check for collisions (rare) |
| Counter, scrambled | short, unique, not obviously in sequence | the scrambling is not real encryption |

How likely are collisions with random 7-character codes?

```rust
const DIGITS: &[u8] = b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz";
const SPACE: u64 = 62u64.pow(7);

fn encode(mut n: u64) -> String {
    let mut out = [b'0'; 7];
    for slot in out.iter_mut().rev() { *slot = DIGITS[(n % 62) as usize]; n /= 62; }
    String::from_utf8(out.to_vec()).unwrap()
}

/// A bijection modulo 62^7: neighbours land far apart, and nothing collides.
fn scramble(id: u64) -> u64 { ((id as u128 * 1_580_030_173_559 + 982_451_653) % SPACE as u128) as u64 }

fn main() {
    println!("{SPACE} codes");
    for id in 1..=3 { println!("{id} -> {}", encode(scramble(id))); }
    let taken = 1.2e9;                              // ten years
    println!("a random code is taken with probability {:.3}%", 100.0 * taken / SPACE as f64);
}
```

```output
3521614606208 codes
1 -> RpkFqyS
2 -> teQ1ROV
3 -> LT5n1oY
a random code is taken with probability 0.034%
```

0.03%: with random codes, just try again if the primary key refuses. This is simple, needs no coordination, and cannot be guessed. **Decided.**

**Data.** `links(code PRIMARY KEY, url, created_at)`. There is only one question to answer: `code → url`. That is a key–value lookup, so any database would do. We take PostgreSQL, because we know it.

**Design.**

```text
client -> CDN/load balancer -> app (3x, stateless) -> cache -> PostgreSQL + replica
                                 |-> click events -> queue -> hourly counts
```

**Going deep.**

- *Reading* must always work. Cache with a high hit rate (links never change! an ideal case); then the replica; so links go on working even if the primary database is down. Creating may fail briefly.
- *Counting*: not `UPDATE clicks = clicks + 1` in the request path; a popular link would be a hot row. Collect events, count in batches. Losing a few is acceptable (asked in step 1!).
- *Abuse*: rate limit for creation, check against lists of malicious pages, a way of blocking.
- *At 100 times*: partition by `code`. It is random, so it is ideal.

**Operation.** Latency and error rate of the redirect, cache hit rate, backlog of the queue. Cost: a few hundred euros a month.

That is a complete design. Note what is *not* in it: Kafka, microservices, Cassandra, Kubernetes. The estimate said that they are not needed.

## Typical trade-offs

| For | Against |
|---|---|
| Consistency | latency, availability |
| Reading fast (copies, precomputed) | writing fast, simplicity |
| Normalised | few joins |
| Synchronous (simple, immediate) | asynchronous (decoupled, robust) |
| Build | buy |
| Flexible | simple |

## Mistakes

- They start with a technology instead of with the question.
- They do not calculate. "Millions of users" may mean 5 requests per second.
- They build everything for a scale that never comes.
- They look only at the good case. Ask at every arrow: what if this fails or gets slow?
- Naming a box ("then Kafka") without being able to say why.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Functional / non-functional requirements | What it does / how well |
| Capacity planning | Estimating the resources |
| Read-heavy, write-heavy | Which predominates |
| Hot path | The way of most requests |
| Trade-off | One against the other |
| Fan-out | One request creates many |
| Single point of failure | If this is missing, everything is down |
| Build vs. buy | Doing it yourself or renting it |

## Exercises

1. Go through the steps for a **pastebin** (texts up to 1 MB, optionally expiring).
2. The same for a **rate limiter** that is shared by 50 servers.
3. For one of your own systems: draw the boxes from memory, and write at each arrow what happens if it fails.

<details><summary>Hints</summary>

1. Nearly the shortener, but the *content* belongs in an object store and only the metadata in the database. Expiry: an index on the date and a job, or the lifecycle rules of the store. If reading: check the date, so that nobody sees anything expired before the job runs.
2. Token bucket in Redis, one atomic script per key. If Redis is down: let everything through (fail open)? Latency per request 0.5 ms; or local shares that are balanced every second.

</details>

## Going deeper

- *System Design Interview*, Alex Xu, two volumes: many examples in this form.
- *Designing Data-Intensive Applications*, for the depth.
- "The Architecture of Open Source Applications" (free online).
