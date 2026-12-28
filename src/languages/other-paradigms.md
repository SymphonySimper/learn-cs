# Logic, dataflow and other paradigms

Beyond procedures, objects and functions there are styles that few people use daily, and that change how you think once you know them. Several live on inside tools that you use all the time.

## Logic programming

In **Prolog** you state facts and rules, and then ask:

```prolog
parent(ann, bob).
parent(bob, cid).
parent(bob, dora).

ancestor(X, Y) :- parent(X, Y).
ancestor(X, Y) :- parent(X, Z), ancestor(Z, Y).

?- ancestor(ann, Who).       % Who = bob ; Who = cid ; Who = dora
?- ancestor(Who, dora).      % the same rule, asked backwards
```

`:-` reads "is true if". The system searches for values that make the question true, by **unification** (which you know from type inference) and backtracking. There is no direction of input and output. The same rule finds descendants and ancestors.

**Datalog** is a smaller version: every query ends, and it is computed from the bottom up. Begin with the facts, apply the rules, add what follows, and repeat until nothing new appears:

```python
parent = {("ann", "bob"), ("bob", "cid"), ("bob", "dora")}

ancestor = set(parent)
while True:
    new = {(x, y) for (x, z) in parent for (z2, y) in ancestor if z == z2}
    if new <= ancestor: break          # fixed point
    ancestor |= new

print(sorted(y for x, y in ancestor if x == "ann"))
print(sorted(x for x, y in ancestor if y == "dora"))
```

```output
['bob', 'cid', 'dora']
['ann', 'bob']
```

Datalog is having a renaissance in program analysis (CodeQL), in authorisation ("may this user see this document?"), and in databases. SQL's recursive queries are a part of it.

## Constraint programming

State variables, their possible values and rules, and let a solver search. `X + Y = 10, X > Y`. Timetables, puzzles, configuration. The layout system Auto Layout on Apple devices solves linear constraints between edges of windows.

## Array programming

In **APL** and its descendants (J, K, BQN), and also in NumPy, functions work on whole arrays. No loops:

```python
data = [3, 1, 4, 1, 5, 9, 2, 6]

# In APL: (+/data)÷≢data  is the average.  Here the same idea, spelled out:
mean = sum(data) / len(data)
above = [x > mean for x in data]             # a mask, as with SIMD
print(mean, sum(above))
```

```output
3.875 4
```

The gain is more than brevity. "The whole array" is the natural unit for SIMD and GPUs. All of deep learning is array programming: PyTorch and JAX describe operations on tensors.

## Dataflow and reactive programming

In a spreadsheet, you write `=A1+B1`, and when A1 changes, the sum follows. You describe *dependencies*, not steps. The system computes in topological order whatever is affected.

```python
class Signal:
    running = None
    def __init__(self, value): self.value, self.readers = value, set()
    def get(self):
        if Signal.running: self.readers.add(Signal.running)
        return self.value
    def set(self, value):
        self.value = value
        for effect in list(self.readers): effect()

def effect(fn):
    def run():
        Signal.running = run
        fn()
        Signal.running = None
    run()

price, count = Signal(10), Signal(2)
effect(lambda: print("total:", price.get() * count.get()))
count.set(5)
price.set(12)
```

```output
total: 20
total: 50
total: 60
```

This is how the reactivity of Svelte, Vue and Solid works: any code that *reads* a signal while running is noted as depending on it. Build systems, incremental compilers and stream processors are the same idea on a larger scale.

**Visual** dataflow languages (Max/MSP for sound, shader graphs in game engines, LabVIEW) draw the graph.

## Stack languages

In **Forth**, everything works on a stack, without named arguments:

```text
: square dup * ;        define: duplicate the top, then multiply
5 square .              prints 25
```

Programs are compositions: writing two words one after another *is* function composition. A Forth system fits in a few kilobytes. It has run boot loaders and spacecraft. PostScript, which describes pages for printers, is of this family.

## Metaprogramming

Programs that produce or change programs:

- **Textual macros** (C): no understanding of the syntax. Dangerous.
- **Syntactic macros** (Lisp, Rust): functions from syntax trees to syntax trees. In Lisp, code *is* a list, so writing macros is natural, and whole language features are libraries.
- **Compile-time execution** (Zig's `comptime`, C++'s `constexpr`): ordinary code, run by the compiler.
- **Reflection** (Java, C#): a program inspects itself while running.
- **Code generation**: a tool writes source files.

Use the weakest that is enough: function, then generics, then macro. Macros hide what is going on from readers and from tools.

**Aspect-oriented programming** adds things such as logging or transactions to many methods "from outside". Decorators and middleware are its tamer heirs.

## Event-driven programming

"When this happens, do that." User interfaces, web servers, microcontrollers. The flow is decided from outside (**inversion of control**: "don't call us, we'll call you"). It is easy to extend and can be hard to follow, because no place in the code shows the sequence.

## Probabilistic programming

Describe how data comes about, including chance ("a coin with an unknown bias gives these flips"), and let the system infer the unknown. Stan and PyMC are used in science, and Bayes' theorem is the machinery.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Unification | Making two terms equal by choosing variables |
| Horn clause, Datalog | "This if these"; a small logic language |
| Fixed point | Repeating until nothing changes |
| Reactive, signal | Updates itself when inputs change |
| Glitch | A moment when a reactive value mixes old and new inputs |
| Concatenative | Programs built by writing words in sequence |
| Hygienic macro | One whose names do not clash with yours |
| Reflection | A program inspecting its own structure |
| Inversion of control | The framework calls you |

## Exercises

1. Write the rules for "sibling" and "cousin" in Prolog.
2. Extend the signals by `computed` values that depend on others and can be depended on.
3. In the signal example, `price` and `count` are both changed, one after the other. How do you avoid the intermediate total?
4. Which paradigm is a Makefile? CSS? A Dockerfile?

<details><summary>Answers</summary>

1. `sibling(X, Y) :- parent(P, X), parent(P, Y), X \= Y.` and `cousin(X, Y) :- parent(A, X), parent(B, Y), sibling(A, B).`
2. A computed value is a signal whose value is set by an effect.
3. **Batching**: collect affected effects in a set while changes are being made, and run each once at the end.
4. Declarative dataflow (with imperative commands); declarative, rule-based; imperative, though it looks declarative.

</details>

## Going deeper

- *The Art of Prolog*, Sterling and Shapiro.
- *Out of the Tar Pit*, Moseley and Marks (paper): where complexity in software comes from.
- "Notation as a Tool of Thought", Kenneth Iverson, on APL.
