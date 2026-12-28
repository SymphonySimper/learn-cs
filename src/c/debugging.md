# Debugging and profiling

Debugging is not a talent. It is the scientific method with fast feedback. Most time is lost by changing things at random. This chapter gives you a procedure, and the tools.

## The method

1. **Reproduce it.** A bug that you can trigger at will is half solved. Write down the exact input, version and environment.
2. **Shrink it.** Remove everything that is not needed. Often the cause appears on the way.
3. **State what you believe**, as something that can be tested: "at line 40, `count` is 5".
4. **Test the belief** in the cheapest way: a print, a debugger, an assertion.
5. **Halve the search space.** Is the value already wrong in the middle? Then the cause is in the first half. Ten halvings search a thousand places.
6. **Fix the cause, not the symptom.** If you added a null check, ask why it was null.
7. **Add a test** that fails without the fix. Then ask where else the same mistake might be.

Read the error message. All of it, slowly. The first error counts, and the ones after it are often only consequences.

If you are stuck, explain the problem aloud to someone, or to a rubber duck. You will hear the step you never checked. Check your assumptions too: is this file even the one being run?

**`git bisect`** halves over time instead of space. Tell it a good and a bad commit, and it finds the guilty one in \\( \log_2 n \\) steps. With a script, it does so on its own:

```bash
git bisect start HEAD v1.2 && git bisect run ./test.sh
```

## The debugger

Compile with `-g -O0` (or `-Og`), then run `gdb ./program` (or `lldb`). About ten commands are enough:

| Command | Does |
|---|---|
| `run args` | start |
| `break file.c:42`, `break func` | stop there |
| `break 42 if i == 500` | stop only under a condition |
| `next`, `step`, `finish` | one line; into the call; out of the function |
| `print expr`, `print *p`, `print v[0]@5` | show values; the last prints 5 items |
| `backtrace`, `frame 2` | the chain of calls; look at one of them |
| `watch x` | stop when x *changes* |
| `continue` | go on |

**Watchpoints** solve "who overwrites this variable?" They use special CPU registers, so they cost nothing.

**After a crash**, the system can save a **core dump**, the memory at the time of death. `gdb ./program core` (or `coredumpctl gdb`) opens it, and `backtrace` shows where it happened. So you can examine a crash that you did not see.

**Time travel.** `rr` records a run and replays it exactly, also backwards. See a wrong value, set a watchpoint, and run in reverse to the line that wrote it. For rare races, this is priceless.

**Prints are fine.** They show how a value develops over time, which a debugger does not. Print to `stderr`, because it is not buffered: with `stdout`, the last lines before a crash may be lost.

**Assertions** turn your beliefs into checks: `assert(index < len);`. They stop near the cause instead of far from it, and they document invariants.

## Common patterns

| What you see | First suspicion |
|---|---|
| Crash at an address near 0 | field access through a null pointer |
| Crash inside `malloc` or `free` | the heap was damaged earlier: use ASan |
| Works with `-O0` only | undefined behaviour |
| Works alone, fails in a test suite | shared state, order of tests |
| Fails sometimes | race, uninitialised memory, time, network |
| Off by one | `<` against `<=`, the zero byte |
| Values like 3452816845 | hex `0xcdcdcdcd`: a debug pattern for uninitialised memory |
| Everything hangs, CPU at 0% | deadlock, or waiting for I/O |
| Everything hangs, CPU at 100% | endless loop |

For a program that hangs, attach with `gdb -p PID` and look at the stacks of all threads: `thread apply all bt`.

## Seeing the system calls

`strace` prints each system call, with arguments and result. It answers "which configuration file does it read?" and "what is it waiting for?" in seconds, for any program and without its source:

```bash
strace -f -e trace=openat,connect ./program
```

**eBPF** (tools such as `bpftrace`) does this for the entire system with small overhead. It runs tiny checked programs inside the kernel.

## Profiling

Do not guess what is slow. Even experts guess wrong. A **sampling profiler** interrupts the program about a thousand times per second and notes where it is. Where many samples fall, the time goes:

```bash
perf record -g ./program && perf report
```

A **flame graph** shows it as a picture. The width of a box is its share of the time, and boxes on top were called by those below:

```text
+-----------------------------------------------+
| compare        | memcpy |     |  parse_number  |
+----------------+--------+     +----------------+
|      sort               |     |  parse         |
+-------------------------+-----+----------------+
|                    main                        |
+-----------------------------------------------+
```

Look for wide boxes at the top. (The horizontal order means nothing.)

`perf stat` counts hardware events and tells you *why* something is slow: a low IPC with many cache misses means memory, and many branch misses mean unpredictable branches.

Note the difference between **CPU time** and **wall-clock time**. A request that takes 2 s and uses 10 ms of CPU is waiting. A CPU profiler will show nothing. You need an **off-CPU** profile, `strace -T`, or tracing.

**Amdahl's law** applies here too: a part that takes 5% of the time cannot give more than 5%, even if you make it infinitely fast. The famous sentence by Knuth, "premature optimization is the root of all evil", continues with the statement that we should not pass up our opportunities in the critical 3%.

## Micro-benchmarks

Timing small functions is full of traps: the compiler deletes work whose result is unused, caches are warm, inputs are constant and the branch predictor learns them. Use a library that handles this (Google Benchmark, Criterion for Rust), and check the result in the real program.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Breakpoint, watchpoint | Stop at a place; stop at a change |
| Core dump | The memory of a crashed process |
| Backtrace, stack trace | The chain of active calls |
| Bisecting | Halving to find the guilty change |
| MRE | Minimal reproducible example |
| Regression | Something that worked before and broke |
| Sampling / instrumenting profiler | Looks now and then / measures each call |
| Flame graph | A picture of where time goes, by call stack |
| Hot path | The code that runs most |
| Root cause | The first thing that went wrong |

## Exercises

1. A bug appeared somewhere in 1000 commits. How many tests does bisecting need?
2. A web server is slow, yet its CPU is at 3%. Which tools make sense and which do not?
3. A profile: `parse` 60%, `sort` 30%, other 10%. You make `sort` 10 times faster. What is the overall gain? What if you make `parse` twice as fast instead?
4. Take one of your older projects, build it with ASan or your language's equivalent, and run its tests. Then profile it. Write down one thing that surprised you.

<details><summary>Answers</summary>

1. About 10.
2. A CPU profile shows little. Look at what it waits for: `strace`, traces, slow database queries, locks.
3. 60 + 3 + 10 = 73%, so 1.37 times faster. With `parse`: 30 + 30 + 10 = 70%, 1.43 times. Twice as fast on the bigger part wins.
4. Your own.

</details>

## Going deeper

- *Debugging: The 9 Indispensable Rules*, David Agans.
- Julia Evans's zines and blog, on strace, perf and gdb.
- *Systems Performance*, Brendan Gregg, who invented the flame graph.
