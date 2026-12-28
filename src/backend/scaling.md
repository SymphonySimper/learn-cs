# Scaling and load balancing

"Will this scale?" is asked a lot and seldom precisely. **Scaling** means: twice the load, and with about twice the resources it still works. This chapter shows the usual path from one server to many, and how to calculate beforehand.

## Two directions

**Vertical**: use a larger machine. The program does not have to change. Today this goes surprisingly far: you can get more than 100 cores and terabytes of memory.

**Horizontal**: more machines. No upper limit, better fault tolerance, and all the difficulties of the previous part.

## Little's law

\\[ L = \lambda W \\]

Requests in the system = arrival rate × duration. It *always* holds, whatever the distribution. 1000 requests/s of 200 ms each: 200 at the same time. If each occupies one thread and you have 100 threads, it cannot work. If each needs a database connection for 20 ms, 20 connections are busy.

You can hardly learn a more useful formula in this part.

## Why it gets slow before it is full

At utilisation \\( \rho \\), the waiting time grows roughly like \\( \rho/(1-\rho) \\):

```rust
fn main() {
    let service = 10.0;                                   // ms per request
    for load in [0.5, 0.7, 0.8, 0.9, 0.95, 0.99] {
        println!("{:>3.0}% busy: {:>5.0} ms", load * 100.0, service / (1.0 - load));
    }
}
```

```output
 50% busy:    20 ms
 70% busy:    33 ms
 80% busy:    50 ms
 90% busy:   100 ms
 95% busy:   200 ms
 99% busy:  1000 ms
```

From 50% to 90%, five times as long. So plan for 60–70%, and leave room for a machine to fail.

**Pooling helps**: one queue for ten servers is much better than ten queues, since nobody stands idle while others wait. (Supermarket: one line for all checkouts.)

## The limits of parallelism

**Amdahl** (from the machine part): the serial part sets the ceiling. The **universal scalability law** adds a second term, *coordination*, which grows with the square of the number. So there is a point from which *more* machines make it *slower*.

\\[ X(N) = \frac{\gamma N}{1 + \alpha (N-1) + \beta N (N-1)} \\]

\\( \alpha \\) stands for queueing for something that all share. \\( \beta \\) stands for the cost when everybody has to talk with everybody.

## The usual path

1. **One server** with everything on it. This is enough for longer than most people think. 100 requests/s is 8 million a day.
2. **Database on its own machine.**
3. **CDN** for files. Often removes 90% of the traffic.
4. **Several application servers** behind a load balancer. They are stateless, so this is easy.
5. Put a **cache** in front of the database.
6. **Read replicas.** Watch the lag.
7. **Queue** for everything that is not urgent.
8. **Split off** single parts with special load.
9. **Partition** the database. This is the hardest step, so it comes last.

At each step: *measure* first what the bottleneck is. Optimising something else brings nothing.

## Percentiles

The average lies. If 99 requests take 10 ms and one takes 5 s, the average is 60 ms, which nobody has experienced.

- **p50**: what the typical user gets.
- **p99**: only one request in a hundred is slower. If a page consists of 50 requests, then 40% of all *pages* meet at least one such.

Percentiles cannot be averaged. The p99 of ten servers is *not* the mean of the ten p99s. Add up histograms.

## Load tests

- Test with realistic data and a realistic mix of requests.
- **Open** model: requests come at a fixed rate, regardless of whether the server is keeping up. That is reality. In a **closed** model, 50 simulated users wait politely for the answer, and so the load falls exactly when the server gets slow. The results are far too good (**coordinated omission**).
- Raise until it breaks. What breaks first? How does it behave beyond that, does it recover?

Tools: k6, `wrk2`, `oha`.

## Autoscaling

Starting machines by load saves money. But: starting takes minutes, and peaks take seconds. The metric must be right (CPU does not rise if all are waiting for the database). And more application servers can finish off an overloaded database for good. So always a maximum.

**Serverless** (Lambda and the like): the provider scales, down to zero. This is good for irregular load and for small connecting programs. Mind the **cold start**, the many database connections, and the price under continuous load.

## Back-of-the-envelope calculation

Numbers to know:

| | |
|---|---|
| 1 day | ~10⁵ s |
| 1 million per day | ~12/s on average, peak ×3 |
| Memory access | 100 ns |
| SSD access | 100 µs |
| Within the data centre | 0.5 ms |
| Around the world | 150 ms |
| One server, simple requests | 10,000–100,000/s |
| PostgreSQL, simple transactions | ~10,000/s |

Example, a photo service: 10 million users, 10% active per day, each looks at 50 photos and uploads 0.2.

- Reading: 1M × 50 / 10⁵ = 500/s, peak 1500/s. This is harmless, and with a CDN it is next to nothing.
- Uploading: 200,000/day = 2/s.
- Storage: 200,000 × 3 MB = 600 GB/day, 220 TB per year. **That** is the problem: object store, and compression.

Five lines, and you know where to look.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Scale up / out | Larger machine / more machines |
| Throughput, QPS, RPS | Requests per second |
| Concurrency | At the same time in the system |
| Utilisation, saturation | How busy; how much is waiting |
| Tail latency, p99 | The slow end |
| Headroom | Reserve |
| Coordinated omission | Measuring error in load tests |
| Elasticity | Adapting automatically |
| Bottleneck | What limits the whole |

## Exercises

1. 300 requests/s, each needs the database for 50 ms. How many connections are busy on average? How many do you configure?
2. After doubling the application servers, the throughput stays the same. What is your first suspicion?
3. Estimate: a messenger with 100 million active users per day, 40 messages each of 100 bytes. Messages per second? Storage per year?

<details><summary>Answers</summary>

1. 15. With reserve, perhaps 25–30.
2. The bottleneck is behind them: the database, a lock, an external service.
3. 4 billion/day = 40,000/s, peak over 100,000. 400 GB/day, 150 TB a year, ×3 for copies.

</details>

## Going deeper

- *Systems Performance*, Brendan Gregg.
- "How NOT to Measure Latency", Gil Tene (talk).
- "Latency Numbers Every Programmer Should Know" (interactive versions online).
- *The Art of Capacity Planning*, Arun Kejariwal and John Allspaw.
