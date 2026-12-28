# Observability and operations

Your program is running, somewhere, for people you do not see. How do you know that they are well? **Observability** means being able to find out from outside what is going on inside, even for questions you had not thought of beforehand.

## Three kinds of signals

**Logs**: single events. Structured, not prose:

```text
{"time":"2026-03-01T14:03:11Z","level":"error","msg":"payment failed","order":17,"code":"card_declined","trace":"4bf92f35","ms":212}
```

Then you can filter and count by `code`. Never log passwords, tokens or card numbers. And think of personal data: logs are kept for long, and many people read them.

**Metrics**: numbers over time. Cheap, even at a million requests, because only sums are stored. *Counters* (requests), *gauges* (memory in use), *histograms* (duration). Danger: **cardinality**. Each combination of labels is a series of its own. With `user_id` as a label, you have a million of them.

**Traces**: the path of *one* request through all services, as a tree of **spans** with start and duration. For this, a trace ID travels in the headers (`traceparent`). They show at once where the time goes:

```text
GET /order/17                          |==============================| 480 ms
  auth                                 |=|                               20
  SELECT order                           |=|                             15
  SELECT line  x 40                        |====================|       310   <- N+1!
  shipping service                                              |=====|  95
```

**OpenTelemetry** is the open standard for all three.

The newer view: store **wide events**, one per request with 100 fields, and compute everything else from them. Then you can ask: "What do the slow requests have in common?"

## Which numbers?

For services, **RED**: **r**ate, **e**rrors, **d**uration. For resources, **USE**: **u**tilisation, **s**aturation (queue), **e**rrors. Those four or five on one screen are worth more than 200 graphs.

## A histogram for percentiles

Storing all durations is too expensive. So count in buckets whose width grows with the value:

```rust
/// Buckets grow by 10% each, so any answer is wrong by at most about 10%.
struct Histogram { counts: [u64; 200], total: u64 }

impl Histogram {
    fn record(&mut self, ms: f64) {
        self.counts[((ms.max(0.01) / 0.01).ln() / 1.1f64.ln()) as usize] += 1;
        self.total += 1;
    }
    fn percentile(&self, p: f64) -> f64 {
        let mut left = (self.total as f64 * p).ceil() as u64;
        for (i, &c) in self.counts.iter().enumerate() {
            if c >= left { return 0.01 * 1.1f64.powi(i as i32 + 1); }
            left -= c;
        }
        f64::NAN
    }
    fn merge(&mut self, other: &Self) {                        // possible, unlike with percentiles
        for (a, b) in self.counts.iter_mut().zip(other.counts) { *a += b; }
        self.total += other.total;
    }
}

fn main() {
    let new = || Histogram { counts: [0; 200], total: 0 };
    let (mut fast, mut slow) = (new(), new());
    for i in 0..990 { fast.record(10.0 + (i % 10) as f64); }
    for i in 0..10 { slow.record(900.0 + i as f64 * 10.0); }
    let average = (990.0 * 14.5 + 10.0 * 945.0) / 1000.0;
    fast.merge(&slow);
    println!("average {average:.0} ms, p50 {:.0} ms, p99 {:.0} ms, p99.9 {:.0} ms",
             fast.percentile(0.5), fast.percentile(0.99), fast.percentile(0.999));
}
```

```output
average 24 ms, p50 15 ms, p99 20 ms, p99.9 1020 ms
```

An average of 24 ms, and yet every hundredth user waits for a second.

## SLO: how good is good enough?

- **SLI** (indicator): what is measured. "Share of requests answered without error in under 300 ms."
- **SLO** (objective): the target. "99.9% over 30 days."
- **SLA** (agreement): a contract with penalties. Weaker than the SLO.

The clever part is the **error budget**: 99.9% means that 0.1%, 43 minutes per month, *may* go wrong. If there is budget left, take risks and ship. If it is used up, take care of stability first. So the endless quarrel between "new features" and "stability" becomes a number.

100% is the wrong goal. Your users' Wi-Fi is worse than that.

## Alerting

Wake somebody only if **users are suffering now** and **a human has to act**.

- Alert on **symptoms** (error rate, latency), not on causes (CPU at 90%, so what?).
- **Burn rate**: "at this pace, the monthly budget will be gone in two days".
- Every alert has a **runbook**: what does it mean, what do I look at first?
- An alarm that is regularly ignored gets deleted. **Alert fatigue** kills.

## When something burns

1. **Mitigate first, understand later.** Roll back, switch off, redirect. What was changed last?
2. One person **coordinates** (incident commander), others investigate. One writes along.
3. **Tell** the users, early and honestly.
4. Afterwards, a **blameless postmortem**: timeline, effects, contributing causes, measures with owners. "Human error" is not a cause but the beginning of the question: why was that mistake so easy to make?

## Debugging in production

What is different? Form a hypothesis, look for a comparison: only one version, one region, one customer, one machine? Since when? Binary search over the differences, as in the debugging chapter.

**Continuous profiling** shows where all the machines together spend their CPU time. It costs about 1%.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Telemetry | Logs, metrics, traces |
| Span, trace, context propagation | Section; path; passing on the ID |
| Cardinality | Number of different label combinations |
| Sampling | Keeping only a part (best: all errors and slow ones) |
| SLI, SLO, SLA, error budget | Measured; target; contract; tolerable errors |
| On-call, pager | Whoever is on duty; what wakes them |
| MTTD, MTTR | Mean time until detected; until repaired |
| Runbook, postmortem | Instructions; review |
| Toil | Manual, repetitive work that should be automated |
| SRE | Operations as a software task |

## Exercises

1. SLO 99.95% over 30 days: how many minutes?
2. "Database CPU > 80%" woke you three times this week, and there was nothing. What do you change?
3. Which labels for an HTTP metric? Path, status, method, user ID, server?

<details><summary>Answers</summary>

1. 21.6 minutes.
2. Delete it, or show it only on the dashboard. Instead alert on latency and errors of requests. Perhaps a notice during the day about growth.
3. The *route* (`/orders/:id`, not `/orders/17`), status, method, server. The user ID belongs in logs and traces.

</details>

## Going deeper

- *Site Reliability Engineering* and *The Site Reliability Workbook*, Google. Free online.
- *Observability Engineering*, Majors, Fong-Jones and Miranda.
- "How Complex Systems Fail", Richard Cook. 18 short points, read them.
