# Performance engineering

Making programs fast is less a matter of tricks than of method. Whoever guesses is nearly always wrong, even after twenty years.

## First: how fast could it be?

Before measuring, estimate. From the machine part:

| | |
|---|---|
| Simple calculation | 0.3 ns |
| L1 / L2 / L3 | 1 / 4 / 15 ns |
| Main memory | 100 ns |
| Read 1 MB from memory | 50 µs |
| SSD, random read | 50–100 µs |
| Network within the data centre | 500 µs |
| Across the ocean | 80–150 ms |

"Summing 100 MB of numbers": at 10–20 GB/s about 5–10 ms. If your program takes 3 seconds, then there's a factor of 300 in it. This number tells you whether searching is worthwhile.

## The method

1. **Goal**: "p99 under 100 ms". Otherwise you never finish.
2. **Reproduce** with real data and quantities.
3. **Profile.** Where does the time go?
4. *One* change to the largest item.
5. Measure again. No gain? *Take it out.*

**Amdahl**: if a part makes up 5% of the time, you gain at most 5%, even if you make it infinitely fast.

**USE** for each resource: utilisation, saturation, errors.

## Profilers

- **Sampling** (`perf`, `samply`, py-spy): looks 1000 times a second at where the program is. Hardly disturbs.
- **Flame graph**: width = share of the time, height = depth of calls. Look for wide plateaus. The horizontal order means nothing.
- **Off-CPU**: where does it *wait*? A CPU profiler doesn't see that. If the CPU is at 10% and it's nevertheless slow, then look there.
- **Counters** (`perf stat`): cache misses, wrongly predicted branches, instructions per cycle.

```bash
perf record -g ./program && perf report
```

## The order of the levers

From large to small:

1. **Don't do it.** Is anyone using the result?
2. **Better algorithm.** O(n²) → O(n log n) beats everything.
3. **Do it less often**: cache, batch, only what has changed.
4. **Less input/output.** N+1 queries, small `write` calls.
5. **Data layout.** Sequential, compact, no chains of pointers.
6. **Less allocating and copying.**
7. **In parallel.**
8. **SIMD, assembly.** Last.

```rust
use std::collections::HashMap;
use std::hint::black_box;
use std::time::Instant;

fn time<T>(name: &str, mut f: impl FnMut() -> T) {
    let mut best = f64::INFINITY;                             // the fastest of several: the least disturbed
    for _ in 0..5 { let t = Instant::now(); black_box(f()); best = best.min(t.elapsed().as_secs_f64()); }
    println!("{name:<34}{:>9.2} ms", best * 1000.0);
}

fn main() {
    let n = 8_000usize;
    let ids: Vec<u64> = (0..n as u64).map(|i| i.wrapping_mul(2654435761) % 1_000_003).collect();
    let wanted: Vec<u64> = ids.iter().rev().map(|i| i + 1).collect();
    time("search in the list, O(n*n)", || wanted.iter().filter(|w| ids.contains(w)).count());
    time("hash map, new for each query", || wanted.iter().step_by(80).filter(|w| {
        ids.iter().map(|i| (*i, ())).collect::<HashMap<_, _>>().contains_key(w) }).count());
    time("hash map, built once", || {
        let set: HashMap<u64, ()> = ids.iter().map(|i| (*i, ())).collect();
        wanted.iter().filter(|w| set.contains_key(w)).count()
    });
    time("sorted, binary search", || {
        let mut s = ids.clone(); s.sort_unstable();
        wanted.iter().filter(|w| s.binary_search(w).is_ok()).count()
    });
}
```

```text,sample
search in the list, O(n*n)             7.54 ms
hash map, new for each query           6.01 ms
hash map, built once                   0.11 ms
sorted, binary search                  0.10 ms
```

(The second does only one eightieth of the queries, and is still slow. The right data structure in the wrong place doesn't help.)

## Measuring honestly

- **Release build**, always.
- **`black_box`**, otherwise the compiler deletes your experiment.
- **Repeat**, and look at the *distribution*. Averages hide the outliers that users feel.
- **Warm or cold** cache? Decide.
- Beware of: turbo, energy saving, other programs, even the length of an environment variable.
- **Coordinated omission**: if your load generator waits politely for the slow answer before asking the next question, it doesn't measure what waiting users experience. Send at a *fixed rate*.
- Microbenchmarks lie: in the real program, others occupy the cache.

`hyperfine` for commands, `criterion` for functions.

## Latency under load

From the queueing chapter: at 50% utilisation, waiting time = working time. At 90%: nine times. So never plan for 100%.

**Tail latency**: with 100 parallel requests, each with 1% chance of being slow, 63% of all pages are slow. The rare becomes the normal.

## Memory

`heaptrack`, `valgrind --tool=massif`. Look for: strings in many copies, half-empty `Vec`s, maps with small values. **Leaks** in languages with a garbage collector: caches without a limit, forgotten listeners.

## Performance as a feature

- **Budgets** in CI: "start under 200 ms".
- Continuous profiling in operation.
- "Premature optimisation is the root of all evil" (Knuth) refers to *small* gains in *unimportant* places. It continues: "Yet we should not pass up our opportunities in that critical 3%." It's no excuse for thoughtless design. Architecture and data formats can hardly be made fast afterwards.
- Stop when the goal is reached.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Hot path | What runs constantly |
| Flame graph | Picture of the profile |
| p50, p99 | Half / 99% are faster |
| Throughput, latency | Quantity per time; duration of one |
| Speed-up | Old time / new time |
| Mechanical sympathy | Writing with an understanding of the machine |
| Regression | Has got slower |
| Fast path, slow path | Short way for the usual case |
| Microbenchmark | Measures one small thing |

## Exercises

1. Estimate, then measure: how long does it take to count the lines of a 1 GB file?
2. Profile a program of yours. Beforehand write down where you suspect the time. Were you right?
3. A function takes 30% of the time. You make it 3 times faster. How much faster is the whole?

<details><summary>Answers</summary>

3. 1 / (0.7 + 0.1) = 1.25.

</details>

## Going deeper

- *Algorithms for Modern Hardware*, Sergey Slotin. Free online.
- *Systems Performance*, Brendan Gregg, and his website.
- *Performance-Aware Programming*, Casey Muratori.
- "How NOT to Measure Latency", Gil Tene (talk).
