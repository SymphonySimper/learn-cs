# Scheduling

There are more threads that want to run than cores. Someone has to decide who runs, where and for how long. That is the **scheduler**. The same theory applies to thread pools, print queues, kitchens and your own to-do list.

## The context switch

To switch from thread A to B, the kernel saves A's registers, loads B's, and, if they belong to different processes, changes the page table. This takes 1–2 µs directly. The hidden cost is larger: B finds the caches full of A's data.

So long slices waste less, and short slices react faster. Typical values are 1 to 10 ms.

A scheduler is **preemptive** if it can take the CPU away, and **cooperative** if threads have to give it up themselves. Operating systems are preemptive today. Cooperative scheduling lives on inside programs: JavaScript's event loop, Python's asyncio, async Rust. One task that never yields blocks all others there.

## What are we optimising?

- **Turnaround time**: from arrival to completion. Matters for batch jobs.
- **Response time**: from arrival to the first reaction. Matters for people.
- **Throughput**: jobs per second.
- **Fairness**: everybody gets a share.
- **Deadlines**: for audio, robots and brakes.

They conflict. No policy is the best at all of them.

## Simple policies

Three jobs arrive together: A needs 10 s, B 1 s and C 1 s.

**First come, first served** (FIFO): A, B, C complete at 10, 11 and 12, so 11 on average. The short ones are stuck behind the long one. This is the **convoy effect**, known from supermarkets.

**Shortest job first** (SJF): B, C, A complete at 1, 2 and 12, on average 5. One can prove that no other order has a lower average. But you must know the lengths in advance, and a stream of short jobs can make a long one wait for ever (**starvation**).

**Round robin**: each gets a short slice in turn. It is good for response time and fair, but bad for turnaround.

```c
#include <stdio.h>

int main(void) {
    const char *name = "ABC";
    int need[] = {10, 1, 1};
    int left[] = {10, 1, 1}, t = 0, done = 0;
    double turnaround = 0;
    for (int i = 0; done < 3; i = (i + 1) % 3) {      /* round robin */
        if (!left[i]) continue;
        t++;
        if (--left[i] == 0) {
            printf("%c (needs %2d) is done at %2d\n", name[i], need[i], t);
            turnaround += t;
            done++;
        }
    }
    printf("average %.1f\n", turnaround / 3);
}
```

```output
B (needs  1) is done at  2
C (needs  1) is done at  3
A (needs 10) is done at 12
average 5.7
```

Round robin comes close to the best average here without knowing the lengths.

## Learning from the past

The scheduler does not know the future, but it can watch. **Multi-level feedback queues** (MLFQ) have several priorities:

1. New threads start at the top.
2. A thread that uses its entire slice moves down. It is computing, so it cares about throughput.
3. A thread that gives up the CPU early stays high. It is waiting for a person or a device, so it cares about response.
4. From time to time, everyone is moved back to the top, so that nobody starves.

This approximates shortest job first without knowing anything. Windows and macOS work along such lines.

## Fair sharing

Linux used **CFS** (the Completely Fair Scheduler) from 2007. Each thread has a **virtual runtime**, the time it has used, divided by its weight. Always run the thread with the smallest one. Threads are kept in a balanced tree (red-black), ordered by that value.

Since version 6.6, Linux uses **EEVDF** (earliest eligible virtual deadline first). It keeps the idea of fair shares and adds deadlines, so that threads which need quick reactions can ask for short slices.

**Nice values** from −20 to 19 set the weight. The nicer you are, the less you get. **cgroups** share the CPU among *groups*, and this is how containers get "half a core".

A trap in Kubernetes: a CPU *limit* of 0.5 is enforced per period of 100 ms. If your 8 threads use up the 50 ms in the first 7 ms, the container stands still for the remaining 93 ms. This is **CPU throttling**, and it shows up as strange p99 latency.

## Many cores

With one queue for all cores, everybody fights for its lock. So each core has its own **run queue**, and idle cores **steal** work from busy ones. Moving a thread means that its data is in the wrong cache, so schedulers prefer to leave it where it was (**affinity**).

**Work stealing** appears in many runtimes: Go, Java's ForkJoinPool, Tokio and Rayon. Each worker takes from one end of its own queue, and thieves take from the other end.

## Priorities can turn upside down

A low-priority thread L holds a lock. High-priority H needs it and waits. Now medium-priority M, which needs no lock, wakes up and keeps L from running. So M effectively blocks H. This is **priority inversion**.

It happened in 1997 on Mars. The Pathfinder lander kept resetting itself, until engineers on Earth found the cause and switched on **priority inheritance**: the thread that holds a lock temporarily gets the priority of the most important waiter.

## Real time

**Real-time** does not mean fast. It means *predictable*: the right answer too late is a wrong answer.

- **Hard**: a missed deadline is a failure. Airbags, motor control.
- **Soft**: a missed deadline is a nuisance. Audio, video, games.

With periodic tasks, **rate-monotonic** scheduling (shorter period, higher priority) is common. **Earliest deadline first** is optimal on a single core as long as the total load is at most 100%.

## Load average

`uptime` shows three numbers: the average number of threads that were running or wanted to run over 1, 5 and 15 minutes. On Linux, threads waiting for the disk count too. With 8 cores, a load of 8 means "just full". A load of 40 with idle CPUs means that many are stuck waiting for storage.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Preemption | Taking the CPU away from a running thread |
| Time slice, quantum | How long a thread may run |
| Starvation | Never getting a turn |
| Convoy effect | Short jobs stuck behind a long one |
| Head-of-line blocking | The same thing in queues and networks |
| Work stealing | Idle workers taking from busy ones |
| CPU affinity, pinning | Keeping threads on certain cores |
| Priority inversion | A low-priority thread holding up a high-priority one |
| Jitter | Variation of timing |
| CPU-bound, I/O-bound | Limited by computing, or by waiting |

## Exercises

1. Jobs of 6, 2, 8 and 3 minutes arrive together. What is the average turnaround with FIFO in this order, and with SJF?
2. Your thread pool executes work for the CPU. How many threads do you choose on 8 cores? What if each task waits 90% of its time for the network?
3. In a web server, short requests queue behind reports that take a minute. What can you do?
4. Why should an audio thread have a high priority although it uses little CPU?

<details><summary>Answers</summary>

1. FIFO: (6 + 8 + 16 + 19)/4 = 12.25. SJF in the order 2, 3, 6, 8: (2 + 5 + 11 + 19)/4 = 9.25.
2. About 8. With 90% waiting, each thread needs 10% of a core, so about 80. Or use asynchronous I/O.
3. Separate queues or pools for the two kinds. It is the supermarket's express checkout. More generally, isolate workloads from each other (**bulkheads**).
4. It must be on time every few milliseconds. Little work, but a hard deadline.

</details>

## Going deeper

- *Operating Systems: Three Easy Pieces*, the chapters on scheduling.
- "The Linux Scheduler: a Decade of Wasted Cores" (paper).
- "What really happened on Mars?", Glenn Reeves and Mike Jones.
