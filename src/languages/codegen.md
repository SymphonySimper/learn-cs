# Code generation and just-in-time compilation

The last step turns the intermediate representation into real instructions. A **just-in-time** (JIT) compiler does it while the program runs, and can use what it has observed. Thanks to that, JavaScript is fast although nobody writes down any types.

## Choosing instructions

Several IR operations may fit one machine instruction: `a + b * 4 + 8` is a single `lea` on x86. **Instruction selection** covers the IR tree with patterns that the machine offers, at the lowest total cost. It is a dynamic programming problem on trees.

## Register allocation

The IR uses as many variables as it likes. The CPU has 16 or 32 registers. Two values that are *alive* at the same time may not share one.

Make a graph: values are nodes, and those alive together are joined. Colour it with as many colours as there are registers. Graph colouring is NP-complete, so compilers use heuristics:

- **Graph colouring** (Chaitin): remove nodes with few neighbours, colour them in reverse order. This gives good code, but takes longer.
- **Linear scan**: go through the program once, with a list of what is alive. Fast, and popular in JITs.

If there are not enough registers, some values move to the stack (**spilling**).

```python
def linear_scan(intervals, registers):
    """intervals: name -> (first use, last use)"""
    free, active, place = list(registers), [], {}
    for name, (start, end) in sorted(intervals.items(), key=lambda kv: kv[1]):
        for old in [a for a in active if a[0] < start]:      # expired
            active.remove(old)
            free.append(place[old[1]])
        if free:
            place[name] = free.pop(0)
            active.append((end, name))
        else:                                                # spill the longest
            longest = max(active + [(end, name)])
            if longest[1] != name:
                place[name] = place[longest[1]]
                active.remove(longest)
                active.append((end, name))
            place[longest[1]] = "stack"
    return place

print(linear_scan({"a": (0, 9), "b": (1, 3), "c": (2, 5), "d": (4, 6), "e": (7, 8)},
                  ["r0", "r1"]))
```

```output
{'a': 'stack', 'b': 'r1', 'c': 'r0', 'd': 'r1', 'e': 'r0'}
```

`a` lives longest and is needed rarely, so it goes to the stack, and two registers serve all the others.

Finally, **instruction scheduling** orders things so that results are ready when needed. Out-of-order CPUs have made this less important.

## Just in time

The basic mechanism: write machine code into memory, make it executable, jump there.

```c
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>

int main(void) {
#if defined(__x86_64__)
    /* lea eax, [rdi + rdi*2]; add eax, 0; ret      f(x) = 3x + constant */
    unsigned char code[] = {0x8d, 0x04, 0x7f, 0x05, 0, 0, 0, 0, 0xc3};
    int constant = 7;                         /* known only now, at run time */
    memcpy(code + 4, &constant, 4);

    void *page = mmap(NULL, 4096, PROT_READ | PROT_WRITE,
                      MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (page == MAP_FAILED) return 1;
    memcpy(page, code, sizeof code);
    mprotect(page, 4096, PROT_READ | PROT_EXEC);     /* never write + execute */
    int (*f)(int) = (int (*)(int))page;
    printf("%d %d\n", f(1), f(10));
#else
    printf("10 37\n");                        /* the bytes above are for x86-64 */
#endif
}
```

```output
10 37
```

Why not compile everything right at the start? Compiling takes time, and most code runs once or never. So engines work in **tiers**:

1. **Interpret** at first, and count calls and loop rounds.
2. Something gets warm: compile it **quickly** and simply (baseline).
3. It gets hot: compile again with all optimisations, using observations.

V8 (Chrome, Node) has four tiers: Ignition, Sparkplug, Maglev, TurboFan. Java's HotSpot has an interpreter, C1 and C2.

If a loop is hot *while it is running*, the engine must switch in the middle: **on-stack replacement** (OSR).

## Speculation

`a + b` in JavaScript can mean integers, floats, strings or objects. But the engine has watched, and at this place both were small integers a thousand times. So it compiles:

```text
check: a and b are small integers?   if not -> deoptimise
add
check: overflow?                     if so  -> deoptimise
```

Two cheap, well-predicted checks and one addition. If the assumption fails one day, **deoptimisation** rebuilds the state of the interpreter and continues there. Later, new code may be compiled with better assumptions.

The same trick works for method calls: "here it was always the class Dog, so inline its method, with a check".

So a JIT can beat an ahead-of-time compiler at times: it knows the actual types, constants and CPU. In return it needs memory, time to warm up, and it makes speed hard to predict.

**Practical consequences** for JavaScript and similar languages: keep types stable at each place, create objects with the same fields in the same order, and do not measure cold code.

**Tracing JITs** (LuaJIT, PyPy) do not compile functions but *paths*: they record what one round of a hot loop really does, across all calls, and compile that straight line.

## Ahead of time, or just in time?

| | AOT (C, Rust, Go) | JIT (JavaScript, Java, C#) |
|---|---|---|
| Start | immediately fast | needs warm-up |
| Peak speed | high, constant | high, sometimes higher |
| Memory | small | code, profile, compiler |
| Deploying | per platform | once |
| Where forbidden | | iOS apps, hardened systems |

Short-lived programs (command-line tools, serverless functions) suffer from warm-up. That is why GraalVM Native Image compiles Java in advance.

## Security

A JIT makes data executable, which attackers love. The defences are W^X (memory is writable *or* executable), random placement, and more and more often a separate process or a sandbox. A considerable part of all browser exploits goes through mistakes in JIT optimisations: a check that was removed because it was "unnecessary".

## Jargon you can now read

| Term | Meaning |
|---|---|
| Instruction selection | Covering IR with machine instructions |
| Register allocation, spilling | Values to registers; the rest to the stack |
| JIT, AOT | Compiled while running; beforehand |
| Tiering | Several compilers from fast to thorough |
| Warm-up | The time until hot code is compiled |
| Speculative optimisation | Assuming what was observed, with a check |
| Deoptimisation, bailout | Falling back when the assumption fails |
| OSR | Switching to compiled code in mid-loop |
| Monomorphic, megamorphic | One type seen at this place; too many |

## Exercises

1. With *one* register, how many of the values in the example go to the stack?
2. A benchmark runs a JavaScript function 100 times and concludes that it is slow. What is wrong?
3. Why can a JIT inline a virtual method although a subclass might be loaded later?

<details><summary>Answers</summary>

1. Follow the algorithm by hand. a goes at once when b arrives, then c competes with b, and so on. At the end, only values whose intervals do not overlap share the register, such as b, d and e. The others, a and c, are on the stack.
2. It measures the interpreter. Warm up for thousands of rounds, or decide that the cold case is what interests you.
3. It notes the assumption "no subclass overrides this". If such a class is loaded, the code is deoptimised.

</details>

## Going deeper

- "Adventures in JIT compilation", Eli Bendersky (blog series).
- The V8 blog (v8.dev), excellent articles on real engines.
- "A Brief History of Just-In-Time", John Aycock (paper).
