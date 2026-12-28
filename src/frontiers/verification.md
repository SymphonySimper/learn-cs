# Formal verification

Tests try out some inputs. A **proof** covers all of them. For most software, that's too expensive, but for the kernel of an operating system, encryption or an aeroplane it is done, and the tools get easier every year.

## A ladder

1. **Types**: small proofs that the compiler carries out all the time. You already use verification.
2. **Model checking**: go through all states of a *model*.
3. **SMT-supported**: annotate code with conditions, and a solver proves them.
4. **Proof assistants**: prove anything, by hand, checked by machine.

The further up you go, the more certainty you get, and the more work it is.

## SAT and SMT

**SAT** (theory part) is NP-complete, and yet modern solvers manage millions of variables. They learn from each dead end (**CDCL**). **SMT** solvers (Z3, cvc5) add numbers, arrays, bit vectors.

The trick for proving "P always holds": ask for an example of **not P**. If there is none, P is proven. If one is found, it is your counter-example.

```python
def solve(clauses, value=()):
    """DPLL: clauses of literals; 3 means x3, -3 means not x3."""
    known = set(value)
    while True:                                                    # forced moves first
        rest = [[l for l in c if -l not in known] for c in clauses if not any(l in known for l in c)]
        if not rest: return known
        if any(not c for c in rest): return None                    # contradiction
        unit = next((c[0] for c in rest if len(c) == 1), None)
        if unit is None: break
        known.add(unit)
    guess = rest[0][0]
    return solve(clauses, known | {guess}) or solve(clauses, known | {-guess})

# Is this optimisation right?  if (a && b) || (a && c)   ==>   if a && (b || c)
# Build a formula "both differ" from gates, and ask for an example.
clauses, names = [], 3                                               # 1 = a, 2 = b, 3 = c
def new(): global names; names += 1; return names
def AND(x, y): z = new(); clauses.extend([[-z, x], [-z, y], [z, -x, -y]]); return z
def OR(x, y): return -AND(-x, -y)
def XOR(x, y): return OR(AND(x, -y), AND(-x, y))

def differ(build):
    global clauses, names
    clauses, names = [], 3
    clauses.append([XOR(*build())])
    s = solve(clauses)
    return "proven: always equal" if s is None else "differs for " + str({n: i in s for i, n in enumerate("abc", 1)})
print("right rule:", differ(lambda: (OR(AND(1, 2), AND(1, 3)), AND(1, OR(2, 3)))))
print("wrong rule:", differ(lambda: (OR(AND(1, 2), AND(1, 3)), AND(1, AND(2, 3)))))
```

```output
right rule: proven: always equal
wrong rule: differs for {'a': True, 'b': False, 'c': True}
```

That's how compiler optimisations are checked (**Alive2** for LLVM) and how circuits are compared.

## Model checking

Describe the system as states and transitions, and let a program visit *all* reachable ones. Ideal for concurrency and protocols, where people are bad and tests are blind.

```python
from collections import deque

def explore(start, steps, ok):
    came, queue = {start: None}, deque([start])
    while queue:
        s = queue.popleft()
        if not ok(s):
            path = []
            while s: path.append(s[1] if len(s) > 1 else s); s = came[s]
            return len(came), path[::-1]
        for t in steps(s):
            if t not in came: came[t] = s; queue.append(t)
    return len(came), None

# Two processes, one lock. State: ((place of 0, place of 1), action, flags)
def broken(s):                                    # look, then set: two separate steps
    (pc, _, locked) = s
    for i in (0, 1):
        def go(to, lock, text): p = list(pc); p[i] = to; return (tuple(p), f"P{i} {text}", lock)
        if pc[i] == "idle" and not locked: yield go("saw it free", locked, "sees: free")
        if pc[i] == "saw it free": yield go("inside", True, "sets the lock, enters")
        if pc[i] == "inside": yield go("idle", False, "leaves")
def atomic(s):                                    # test-and-set in one step
    (pc, _, locked) = s
    for i in (0, 1):
        def go(to, lock, text): p = list(pc); p[i] = to; return (tuple(p), f"P{i} {text}", lock)
        if pc[i] == "idle" and not locked: yield go("inside", True, "takes the lock")
        if pc[i] == "inside": yield go("idle", False, "leaves")

safe = lambda s: s[0] != ("inside", "inside")
for name, system in [("look, then set", broken), ("atomic", atomic)]:
    states, path = explore((("idle", "idle"), "start", False), system, safe)
    print(f"{name}: {states} states,", "BOTH INSIDE: " + " / ".join(path) if path else "never both inside")
```

```output
look, then set: 15 states, BOTH INSIDE: start / P0 sees: free / P1 sees: free / P0 sets the lock, enters / P1 sets the lock, enters
atomic: 5 states, never both inside
```

You get not only "wrong", but the *shortest sequence* leading to it.

**TLA+** (Leslie Lamport) is the best-known language for this. Amazon found bugs in S3 and DynamoDB with it which needed 35 steps, and would never have turned up in a test. You check the *design*, not the code. Two or three days are enough for a first useful specification.

**State explosion** is the limit: states multiply. Remedies: symmetry, small numbers (3 nodes, 2 messages: most errors show up small), symbolic representation.

## Proving code

**Hoare logic** writes {precondition} program {postcondition}. For loops you need an **invariant**: holds before, is preserved by each pass, and at the end gives what you want. You already know this from the proofs chapter.

**Dafny, Verus** (for Rust), **Frama-C**: you write the conditions, and an SMT solver does the rest.

```text
fn binary_search(a: &[u64], x: u64) -> (r: Option<usize>)
    requires sorted(a)
    ensures  match r { Some(i) => a[i] == x,  None => !a.contains(x) }
```

**Proof assistants**: Lean, Rocq (Coq), Isabelle. By **Curry–Howard**, propositions are types and proofs are programs. The compiler checks the proof. Mathematicians are formalising more and more of their field in Lean, and AI systems search for proofs there: they may invent as much as they like, since the checker lets nothing false through.

## What has been achieved

- **seL4**: operating system kernel, proven down to the machine code.
- **CompCert** is a C compiler. When researchers fuzzed all compilers, its proven parts were the only ones without wrong-code errors.
- **HACL\*** and **Fiat Crypto** provide cryptography in Firefox, Chrome and Linux.
- Intel has verified floating-point arithmetic since the Pentium bug (1994, 475 million dollars).

## What it doesn't do

- You prove that the code matches the **specification**. Is *that* right?
- Assumptions about hardware, compiler, environment remain.
- Effort: seL4 needed about 20 lines of proof per line of code.

**For everyday life**: types that exclude nonsense; assertions; property-based tests; TLA+ for the one tricky protocol; `loom` or `kani` for critical Rust code.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Specification | What should hold |
| Safety, liveness | Nothing bad ever; something good eventually |
| Invariant | Holds in each reachable state |
| Counterexample | Way to the error |
| SAT, SMT | Solver for logic; with numbers and so on |
| Symbolic execution | Calculate with unknowns rather than values |
| Refinement | The code implements the model |
| Soundness | Proven really means true |
| Trusted computing base | What one has to believe |

## Exercises

1. Extend the model to three processes. How many states?
2. Is "never both inside" enough? Which lock fulfils it trivially?
3. Give the loop invariant of binary search.

<details><summary>Answers</summary>

2. One that never lets anybody in. You also need *liveness*: everyone who wants to get in does so at some point.
3. If x is in the array, then its place is in [lo, hi).

</details>

## Going deeper

- *Learn TLA+*, Hillel Wayne (learntla.com, free), and Lamport's video course.
- *Software Foundations*, Pierce et al. Free online.
- *Theorem Proving in Lean*, or play the "Natural Number Game".
- "How Amazon Web Services Uses Formal Methods", Newcombe et al.
