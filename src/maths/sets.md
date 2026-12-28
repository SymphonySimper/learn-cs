# Sets, relations and functions

Set theory is the data model of mathematics. Nearly every definition in a paper starts with "Let S be a set of …", in the way that nearly every program starts with type definitions. It is also, directly, the theory behind relational databases and type systems.

## Sets

A **set** is a collection without order and without duplicates: \\( \\{1, 2, 3\\} = \\{3, 1, 2, 2\\} \\).

| Notation | Meaning | In code |
|---|---|---|
| \\( x \in A \\) | x is an element of A | `a.contains(x)` |
| \\( A \subseteq B \\) | A is a subset of B | all of A is in B |
| \\( A \cup B \\) | union | in A or B |
| \\( A \cap B \\) | intersection | in both |
| \\( A \setminus B \\) | difference | in A but not in B |
| ∅ | the empty set | `[]` |
| \\( \lvert A \rvert \\) | cardinality | `a.len()` |
| \\( \mathcal{P}(A) \\) | power set | the set of all subsets |

**Set-builder notation** is a list comprehension:

\\[ \\{\\, x^2 \mid x \in \mathbb{N},\\; x < 5 \\,\\} \\]

```python
print({x * x for x in range(100) if x < 5} == {0, 1, 4, 9, 16})
```

```output
True
```

Read the bar as "such that".

A set over a small universe can be stored as the bits of one integer. Then union is `|`, intersection is `&`, and difference is `& ~`. A single CPU instruction handles 64 elements. File permissions, feature flags and chess programs all use such **bitsets**.

## Tuples and products

An **ordered pair** \\( (a, b) \\) keeps its order. The **Cartesian product** \\( A \times B \\) is the set of all pairs with the first from A and the second from B. Its size is \\( \lvert A \rvert \cdot \lvert B \rvert \\).

Structs are products: a struct with a `bool` and a `u8` has 2 × 256 = 512 possible values. This is why they are called **product types**. A Rust `enum` holds one *or* the other, its counts add, and it is a **sum type**. Counting the values a type allows is a good design tool: if your type has 512 possible values and only 257 make sense, 255 bugs are waiting.

## Relations

A **relation** between A and B is any subset of \\( A \times B \\): a set of pairs. "Is the parent of", "is less than" and "follows" are relations. A table in a relational database is a relation too, with more than two columns. That is where the name comes from, not from links between tables.

A relation on a single set may be:

| Property | Means | `=` | `<` | `≤` | "follows" |
|---|---|---|---|---|---|
| Reflexive | x R x always | yes | no | yes | no |
| Symmetric | x R y gives y R x | yes | no | no | no |
| Antisymmetric | x R y and y R x only if x = y | yes | yes | yes | no |
| Transitive | x R y and y R z gives x R z | yes | yes | yes | no |

Two combinations have names that you will meet constantly.

### Equivalence relations

Reflexive, symmetric and transitive: "is the same as, in some respect". An equivalence relation cuts the set into groups, called **equivalence classes**, in which everything counts as equal.

Whenever you write an equality method, you promise an equivalence relation. If you break the promise, hash tables lose items. Floating point breaks it on purpose: NaN is not equal to itself, so it is not reflexive. That is why Rust gives `f64` only `PartialEq`, and not `Eq`.

### Orders

A relation that is reflexive, antisymmetric and transitive is a **partial order**. If in addition any two elements can be compared, it is a **total order**.

Numbers are totally ordered. Tasks with dependencies are only partially ordered: "compile before link" is fixed, but two independent tests have no order between them. The same goes for commits in Git, and for events in a distributed system, where "which happened first?" sometimes has no answer.

A **topological sort** turns a partial order into some total order that respects it. Build systems and package managers do this all day.

Sorting functions need a comparison that is consistent (a **strict weak order**). In C++, handing `std::sort` a comparator that uses `<=` instead of `<` can crash the program, because the algorithm relies on the order being a real one.

A **lattice** is a partial order where any two elements have a least upper bound (**join**) and a greatest lower bound (**meet**). Sets with union and intersection form one. Lattices return in compiler analysis, and in CRDTs, the data types that merge without conflicts.

## Functions, seen as relations

A function from A to B is a relation where each element of A appears exactly once on the left.

| Name | Meaning | Example |
|---|---|---|
| Injective (one-to-one) | different inputs give different outputs | user → unique user ID |
| Surjective (onto) | each output is reached | product → category, if none is empty |
| Bijective | both, so it can be undone | lossless encoding ↔ decoding |

**The pigeonhole principle:** if you put n + 1 pigeons into n holes, some hole holds two. It is obvious and powerful:

- No hash function to 32 bits can avoid collisions among more than \\( 2^{32} \\) inputs.
- No lossless compressor can shrink every file. There are fewer short files than long ones, so if it shrinks some, it must grow others.

## Infinite sets

Two sets have the same size if there is a bijection between them. By that rule there are as many even numbers as natural numbers: pair n with 2n. Such sets are **countable**: you can list them.

Not every set is. Cantor's **diagonal argument** shows it. Suppose that you had a list of all infinite sequences of bits:

```text
row 0:  [0] 1  1  0 ...
row 1:   1 [1] 0  1 ...
row 2:   0  0 [0] 1 ...
row 3:   1  0  1 [1] ...
diagonal flipped:  1 0 1 0 ...
```

Take the diagonal and flip each bit. The new sequence differs from row n in position n, so it is not in the list. The list was not complete, and no list can be.

This matters for computing. Programs are finite texts, so there are only countably many. Yes/no questions about natural numbers are infinite bit sequences, so there are uncountably many. So most questions have no program that answers them. The theory part turns this trick into a proof about one specific, very practical question.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Cardinality | How many elements. For a database column: how many distinct values |
| Cartesian product | All combinations. An SQL join without a condition gives this by accident |
| Partial order | Some pairs cannot be compared |
| Total order | Every pair can |
| Isomorphism | A bijection that keeps the structure: "the same thing under other names" |
| Idempotent | Doing it twice is the same as doing it once. \\( A \cup A = A \\) |
| Closure | The smallest larger set that has some property |
| Disjoint | Having nothing in common |

## Exercises

1. A type has three `bool` fields: `loading`, `error` and `done`. How many states can it hold? How many make sense?
2. Is "was born in the same month as" an equivalence relation? What are the classes?
3. Is "is a friend of" transitive?
4. Show that among 367 people, two share a birthday.
5. In a set of files, "A imports B" is a relation. What must be true of it for a build order to exist?

<details><summary>Answers</summary>

1. 8 states, and probably 3 or 4 make sense. An enum with those cases makes the others impossible to write.
2. Yes. Twelve classes, one per month.
3. No. Your friend's friend may be a stranger.
4. There are 366 possible birthdays (with 29 February) and 367 people. Pigeonhole.
5. No cycles. Then its transitive closure is a partial order, and a topological sort exists.

</details>

## Going deeper

- *Mathematics for Computer Science*, the chapters on relations and partial orders.
- *Naive Set Theory*, Paul Halmos. Short and beautifully written.
