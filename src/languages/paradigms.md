# Paradigms: ways to think in code

A **paradigm** is a set of ideas about what a program *is*. Is it a list of commands, a collection of objects, a system of equations, a set of facts? Every general-purpose language can compute the same things. They differ in what they make easy, and in what they prevent.

## One problem, four ways

*From a list of orders, sum the totals of those that are paid.*

**Imperative, procedural**: say *how*, step by step, changing variables.

```python
orders = [("ann", 30, True), ("bob", 20, False), ("cid", 50, True)]

total = 0
for name, amount, paid in orders:
    if paid:
        total += amount
print(total)

# Functional: a composition of transformations, nothing changes
print(sum(amount for _, amount, paid in orders if paid))

# Object-oriented: things that know how to behave
class Order:
    def __init__(self, name, amount, paid):
        self.name, self.amount, self.paid = name, amount, paid
    def due(self):
        return self.amount if self.paid else 0

class Ledger:
    def __init__(self, orders):
        self.orders = orders
    def total(self):
        return sum(order.due() for order in self.orders)

print(Ledger([Order(*o) for o in orders]).total())
```

```output
80
80
80
```

**Declarative**: say *what* you want, and let a machine find out how.

```sql
SELECT sum(amount) FROM orders WHERE paid;
```

## The main axis: how, or what

In **imperative** code you control each step. In **declarative** code you describe the result: SQL, HTML, CSS, regular expressions, build files, infrastructure descriptions. Declarative code is shorter, and the machine is free to optimise. The other side of it: when it is slow or wrong, you must understand the hidden machine anyway.

## The family tree

| Paradigm | Main idea | Languages |
|---|---|---|
| Procedural | procedures that change state | C, Pascal, Go |
| Object-oriented | objects with state and behaviour | Smalltalk, Java, C#, Ruby |
| Functional | functions and values that do not change | Haskell, OCaml, Clojure, Elixir |
| Logic | facts and rules, search for answers | Prolog, Datalog |
| Array | operations on whole arrays | APL, NumPy, MATLAB |
| Dataflow, reactive | values that update when their inputs do | spreadsheets, signals in web frameworks |
| Actor | isolated processes with mailboxes | Erlang, Elixir |
| Stack-based | operands on a stack | Forth, PostScript, JVM bytecode |
| Metaprogramming | programs that write programs | Lisp macros, Rust macros |

Most languages today are **multi-paradigm**. Rust has procedural code, pattern matching and closures from functional languages, and methods with interfaces. The question is not which language to use, but which style fits this piece.

## What each one is for

**Procedural** code is closest to the machine and easy to follow. It suits scripts, algorithms and low-level code. In large programs its weakness is state that can be changed from anywhere.

**Object orientation** bundles state with the only code that may change it. It suits simulations, user interfaces, and systems with interchangeable parts.

**Functional** code avoids changing state. It is easy to test, to combine and to run in parallel. It suits transformations of data, compilers, financial logic.

**Logic programming** suits search under rules: type checkers, configuration, program analysis.

A mature program often has a **functional core and an imperative shell**: the decisions are pure functions, and a thin outer layer does the reading, writing and changing.

## Structured programming, or the value of prohibitions

Early programs jumped anywhere with `goto`. In 1968, Dijkstra argued that this makes programs impossible to reason about. Sequence, choice and loop are enough, as Böhm and Jacopini had proved.

The lesson is general. A paradigm is defined at least as much by what it *takes away*:

- structured programming takes away arbitrary jumps;
- functional programming takes away assignment;
- object orientation takes away direct access to other people's data;
- Rust takes away shared mutable state;
- structured concurrency takes away tasks that outlive their parent.

Each loss is a gain, because you can rely on something.

## When something goes wrong: errors in four styles

| Style | Who | You see it in the signature? | If you forget it |
|---|---|---|---|
| Return code | C | no | goes on silently, with rubbish |
| Pair (value, error) | Go | yes | the linter complains, perhaps |
| Exception | Java, Python, C++, JS | usually not | rises until somebody catches it |
| Result type | Rust, Haskell, Swift (similar) | yes | doesn't compile, or a warning |

**How an exception works.** On `throw`, the runtime goes up the call stack, frame by frame, and looks in a table for whether this place has a `catch`. On the way it runs `finally` blocks and destructors (**stack unwinding**). The tables lie outside the normal code, so *without* an error, it costs nothing (**zero-cost exceptions**). With one, it costs microseconds. So never use them for everyday things.

**What makes them difficult**: every call is an invisible exit.

```text
lock();  update_a();  update_b();  unlock();     // what if update_b throws?
```

Locked for ever, and half changed. Against the first: tie cleaning up to the scope (`with`, `defer`, RAII). Against the second there are grades of **exception safety**: *basic* (nothing broken, nothing leaked), *strong* (all or nothing: work on a copy, then swap).

**Checked exceptions** (Java) force you to declare them. Good idea, but in practice many wrote empty `catch` blocks to be rid of them. Result types are the same idea with better syntax: `?` passes on, visibly.

More important than the style is the distinction:

- **Expected** (file missing, input wrong, network gone): part of the task. Handle it, or pass it on with context: "while loading the settings: file not found".
- **Bug** (index out of range, assumption violated): *don't* handle. Stop at once (`panic`, assert), since the state is no longer to be trusted. Catch it only at one outer boundary: one request dies, not the server.

Never catch everything and go on silently. And log an error *once*, at the place where it's dealt with.

## Dimensions along which languages differ

| Question | Options |
|---|---|
| When are types checked? | statically (before running), dynamically (while running) |
| How strict? | "strong": no silent conversions; "weak": many (not well-defined words) |
| Who frees memory? | you, a garbage collector, reference counting, ownership |
| How is it run? | compiled ahead of time, interpreted, JIT |
| Evaluation | strict, lazy |
| Errors | return codes, exceptions, result types |
| Scope | lexical (where it is written), dynamic (who called) |
| Generics | none, erased, one copy per type |

The next chapters go through the important ones. If you know the options, you can learn a new language by asking where it stands on each. It then takes days, not months.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Imperative / declarative | How / what |
| Side effect | Any change visible outside of a function |
| Mutable, immutable | Can change, cannot |
| First-class function | Functions can be stored and passed like values |
| Idiomatic | Written as experienced users of that language would |
| DSL | Domain-specific language, such as SQL |
| Homoiconic | Code has the form of the language's own data, as in Lisp |
| Syntactic sugar | Nicer notation for something that already exists |
| Stack unwinding | Going back up the stack, cleaning up |
| Checked exception | Must be declared or caught |
| Exception safety | What still holds after an error |

## Exercises

1. Write "the three most frequent words in a text" in an imperative and in a functional style. Which one can you read faster a day later?
2. Name something declarative that you use, and a situation in which you had to know how it works inside.
3. Learn enough of a language from a family that you do not know (Haskell, Prolog, APL, Forth) to write FizzBuzz. What felt strange?

<details><summary>Answers</summary>

All three are your own. For the second, a common example: an SQL query that was correct and took a minute, until you looked at its execution plan. Another: a CSS rule that lost against a more specific one.

</details>

## Going deeper

- *Structure and Interpretation of Computer Programs*, Abelson and Sussman.
- *Concepts, Techniques, and Models of Computer Programming*, Van Roy and Haridi.
- *Seven Languages in Seven Weeks*, Bruce Tate.
