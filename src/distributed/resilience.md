# Designing for failure

Things fail. Always, somewhere. The question is whether your users notice. This chapter gathers the patterns that make the difference, and begins with the most important insight: **most large outages do not come from the first fault but from the reaction to it.**

## Numbers

Availability in nines:

| | Downtime per year |
|---|---|
| 99% | 3.7 days |
| 99.9% | 8.8 hours |
| 99.99% | 53 minutes |
| 99.999% | 5 minutes |

**In series**: if your service needs five others, each with 99.9%, then you have at best 0.999⁵ = 99.5%.
**In parallel**: two independent ones with 99% each: 1 − 0.01² = 99.99%.

*Independent* is the crucial word. Two servers in the same rack, with the same configuration, the same certificate and the same bug are not.

## Cascades

A database gets a bit slower. Each request occupies a thread for longer. Threads run out, and requests queue up. Clients run into timeouts and try again, which doubles the load. Now everything is down, and stays down even when the database is fast again, because the queue is full of requests whose senders have long gone.

Against this:

**Timeouts, everywhere.** No limit means "for ever". Good value: a little above the 99.9th percentile. Pass on **deadlines**.

**Retries, limited.** Exponential, with jitter, a budget (10%), at only *one* layer, only for idempotent requests.

**Circuit breaker.** If too many calls fail, stop asking for a while and refuse at once. After a pause, let one through as a test.

```rust
#[derive(Debug, PartialEq, Clone, Copy)]
enum State { Closed, Open { until: u32 }, HalfOpen }

struct Breaker { state: State, failures: u32 }

impl Breaker {
    fn call(&mut self, now: u32, service: impl Fn() -> bool) -> &'static str {
        if let State::Open { until } = self.state {
            if now < until { return "refused at once"; }
            self.state = State::HalfOpen;                       // let one through as a test
        }
        if service() {
            *self = Breaker { state: State::Closed, failures: 0 };
            return "ok";
        }
        self.failures += 1;
        if self.failures >= 3 || self.state == State::HalfOpen {
            self.state = State::Open { until: now + 5 };
        }
        "failed"
    }
}

fn main() {
    let mut b = Breaker { state: State::Closed, failures: 0 };
    for now in 0..14 {
        let result = b.call(now, || !(2..=8).contains(&now));   // service down from 2 to 8
        println!("t={now:>2} {result:<16} {:?}", b.state);
    }
}
```

```output
t= 0 ok               Closed
t= 1 ok               Closed
t= 2 failed           Closed
t= 3 failed           Closed
t= 4 failed           Open { until: 9 }
t= 5 refused at once  Open { until: 9 }
t= 6 refused at once  Open { until: 9 }
t= 7 refused at once  Open { until: 9 }
t= 8 refused at once  Open { until: 9 }
t= 9 ok               Closed
t=10 ok               Closed
t=11 ok               Closed
t=12 ok               Closed
t=13 ok               Closed
```

**Load shedding.** Above the capacity, refuse at once (503) instead of doing everything badly. 80% good answers are better than 100% timeouts. Refuse the unimportant first.

**Bulkheads** (as in a ship). Separate pools for separate purposes, so that slow report generation does not occupy all threads for purchases.

**Backpressure.** Limit each queue. An unlimited queue is a memory leak with a delay.

**LIFO under overload**: who has been waiting longest has probably already left. Serve the newest first.

## Degrade instead of failing

If the recommendations service is down, show bestsellers. If the reviews are missing, show the page without them. Distinguish **hard** dependencies (without them nothing works) and **soft** ones, and *test* that the soft ones really are soft.

Careful with fallbacks that are rarely used: a second path that runs once a year is broken when you need it. Better a path that is always in use (**static stability**): hold enough capacity beforehand, so that upon failure nothing has to be *started*.

## Cells

Rather than one large system for all, ten complete small ones, each for a tenth of the customers. An error hits 10%. **Shuffle sharding**: each customer gets a random pair out of the machines. If one customer brings down their two, hardly anyone else has *exactly* the same two.

## Changes are the main cause

Most outages come from changes. So:

- **Canary**: 1% first, compare, then on. Automatically back if errors rise.
- **Configuration is code.** The largest outages of recent years were configuration changes distributed worldwide within seconds (CrowdStrike in 2024: a data file, 8.5 million computers). Roll them out in stages as well.
- **Feature flags** separate installing from switching on.
- Every change must be **reversible**, and somebody must have tried that.

## Practising failure

**Chaos engineering** (Netflix): deliberately switch off machines in production, by day, when everybody is there. Begin small, with a hypothesis: "If one of three dies, users notice nothing". **Game days**: a team simulates a disaster.

## Simple things have fewer failure modes

- **Constant work**: a system that always does the same, whether little or much is going on, cannot be surprised by a peak.
- Avoid **circular dependencies**: the monitoring tool that runs on the monitored cluster; the login needed to repair the login. (Facebook in 2021: the doors of the data centre depended on the network that was down.)
- **Limits on everything**, and a warning at 70%.
- **Cold start**: does the system start at all from zero, with an empty cache and all clients arriving at the same time?

## Jargon you can now read

| Term | Meaning |
|---|---|
| Fault / failure | A part misbehaves / the whole does not deliver |
| Blast radius | How many are affected |
| SPOF | Single point of failure |
| Cascading failure | One takes the next along |
| Circuit breaker, bulkhead | Stop asking; separate pools |
| Load shedding, graceful degradation | Refuse some; offer less |
| Thundering herd | All at the same moment |
| Canary, blue-green | First a few; two complete environments |
| Static stability | Goes on without having to change anything |
| Correlated failure | Several fail for the same reason |

## Exercises

1. Your service calls 4 others, each with 99.95%. What is your maximum? How do you exceed it?
2. A cache is restarted empty, and the database dies. Name three countermeasures.
3. Health check: `/health` checks database, cache and three services. If one of them is down, the load balancer takes the server out. What happens in the worst case?

<details><summary>Answers</summary>

1. 0.9995⁴ = 99.8%. By making dependencies soft: cached value, default, or work done later through a queue.
2. Let only one request per key through (single flight); warm it up first; limit the load on the database (shedding).
3. All servers report "ill" at once, and *everything* is down, though most pages would have worked. Distinguish "I am alive" from "I am ready", and let the balancer ignore the check if all fail (fail open).

</details>

## Going deeper

- *Release It!*, Michael Nygard. The book on stability patterns.
- *Site Reliability Engineering*, Google. Free online; chapters 21 and 22.
- Amazon Builders' Library: "Timeouts, retries and backoff with jitter", "Static stability".
- github.com/danluu/post-mortems: a collection of real outages. An hour in it teaches more than any theory.
