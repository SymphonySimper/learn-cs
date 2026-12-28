# The map of computer science

Before going into detail, look at the whole country from above. Everything here is explained properly later, so do not worry about unknown words. The aim is only to see how the pieces relate.

## One click, all the way down

You type an address in a browser and press Enter. Here is what happens, and which part of this book explains it.

```text
 1. The key closes a circuit. The keyboard reports it,
    and an interrupt stops the CPU.                          The machine
 2. The kernel turns that into an event and wakes
    the browser.                                             Operating systems
 3. The browser parses the address, and asks DNS which
    number belongs to that name.                             Networks
 4. It opens a connection. Both sides agree on secret
    keys although strangers can hear every word.             Security
 5. The request reaches one of thousands of machines,
    chosen by a load balancer.                               System design
 6. That server asks a database, which finds one row
    out of billions with a few disk reads.                   Databases, Algorithms
 7. The data exists in several places, which have to
    agree on what is true.                                   Distributed systems
 8. An answer was ranked by a trained model.                 Machine learning
 9. The browser parses HTML into a tree, computes a
    layout, and compiles the JavaScript as it runs.          Web, Compilers
10. The GPU fills millions of pixels.                        Graphics
```

All of that takes well under a second. Nobody holds every detail of it in their head at once. What makes it possible is the most important idea in the field.

## The big idea: abstraction

An **abstraction** hides how something works behind a simpler description of what it does. A file is an abstraction: "a named sequence of bytes". Below it are blocks on a flash chip, wear levelling and caches, and you never think about them.

Computing is a stack of these layers. Each one uses the layer below and serves the layer above:

| Layer | What it offers to the layer above |
|---|---|
| Physics | Voltages that can be high or low |
| Logic gates | AND, OR, NOT on bits |
| Circuits | Addition, memory |
| CPU | Instructions |
| Operating system | Processes, files, sockets |
| Programming language | Variables, functions, types |
| Libraries and services | Databases, web servers |
| Application | Something a person wants |

The boundary between two layers is an **interface**. As long as the interface stays the same, either side can change.

Abstractions **leak**. Sometimes a detail from below shows through: a loop over the same data runs ten times slower because of the order in which it touches memory. The reason to learn the lower layers is not that you will work there every day. It is that when a layer leaks, only someone who knows what is under it can explain what they see.

## The questions the field asks

You can sort nearly all of computer science by the question being asked.

- **What can be computed at all?** Some problems have no algorithm, and this can be proved. See the theory part.
- **How fast can it be done?** Algorithms and complexity.
- **How do we build a machine that does it?** Architecture.
- **How do we share that machine between many programs?** Operating systems.
- **How do we tell it what to do?** Programming languages.
- **How do we keep data safe and find it again?** Databases.
- **How do machines work together, although they fail?** Networks and distributed systems.
- **How do we keep out people who want to break it?** Security.
- **How do we show and simulate a world?** Graphics, physics, games.
- **How can a program improve from examples?** Machine learning.
- **How do many people build something large without it collapsing?** Software engineering.

## Ideas that come back everywhere

Watch for these. Each appears in at least five parts of the book under different names.

**Trade-offs.** Faster often costs memory. Safer often costs speed. "What is the best X?" is nearly always the wrong question. "Best for what, and what do I give up?" is the right one.

**Caching.** Keep a copy of what you will need again somewhere closer. CPUs do it, browsers do it, databases do it. All of them then have the same problem: knowing when the copy is out of date.

**Indirection.** Refer to something through a name or address instead of directly, so that you can change what is behind it. Pointers, virtual memory, DNS and load balancers are all this idea.

**Batching.** If each trip has a fixed cost, carry more per trip. This raises **throughput** (work per second), and often also **latency** (the time one item waits).

**Laziness.** Do not do work until someone needs the result.

**Locality.** What was used recently, or is stored nearby, will probably be needed soon.

**Redundancy.** Keep more than one, so that losing one is survivable. Then you have to keep them in agreement.

**Hierarchy.** Trees make big things findable: file systems, DNS, indexes, page tables.

**State is the hard part.** A computation without memory of the past is easy to test, copy and restart. Most difficulty in real systems comes from state that changes, especially when more than one party changes it.

## Numbers worth knowing

These are rough, and hardware differs, but the ratios are what matter. The last column stretches time so that one CPU cycle takes one second.

| Operation | Typical time | If a cycle were 1 second |
|---|---|---|
| One CPU cycle at 4 GHz | 0.25 ns | 1 second |
| Read from L1 cache | 1 ns | 4 seconds |
| Read from L2 cache | 4 ns | 16 seconds |
| Read from main memory | 80 ns | 5 minutes |
| Read 4 KB from a fast SSD | 50 µs | 2 days |
| Round trip inside a data centre | 500 µs | 3 weeks |
| Seek on a spinning disk | 5 ms | 8 months |
| Round trip across an ocean | 150 ms | 19 years |

A nanosecond (ns) is a billionth of a second, a microsecond (µs) a millionth, and a millisecond (ms) a thousandth. A great deal of engineering exists only to avoid moving down this table.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Abstraction | A simpler description that hides how something works |
| Interface | The boundary between two layers, and the rules for crossing it |
| Leaky abstraction | One whose hidden details still affect you |
| Latency | How long one thing takes |
| Throughput | How many things are done per unit of time |
| State | What a system remembers, and so what can change |
| Overhead | Cost that is not part of the useful work |

## Exercises

1. A lorry full of hard drives crosses the country in two days. Compared with an internet connection, how are its latency and its throughput?
2. Name an abstraction you use every day at work, and one time it leaked.
3. From the table: how many reads from main memory fit in one ocean round trip?

<details><summary>Answers</summary>

1. Its latency is terrible (two days before the first byte arrives) and its throughput is excellent. For example, 10 petabytes in 172,800 seconds is about 58 gigabytes per second. This is why cloud providers have shipped physical drives.
2. Your own. A common one: an ORM (a library that turns objects into database queries) that sends one query per item in a loop, so a page needs hundreds of round trips.
3. 150 ms / 80 ns = 150,000,000 ns / 80 ns, which is nearly 1.9 million.

</details>

## Going deeper

- *Computer Systems: A Programmer's Perspective*, Bryant and O'Hallaron. The best single book on the layers from bits to processes.
- *Structure and Interpretation of Computer Programs*, Abelson and Sussman. On abstraction itself. Free online.
- "The Law of Leaky Abstractions", an essay by Joel Spolsky.
