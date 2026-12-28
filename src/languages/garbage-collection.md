# Garbage collection and memory management

Who frees memory? If you do it by hand, you make mistakes. A **garbage collector** (GC) frees what the program can no longer reach. That removes whole classes of errors, and brings its own costs. Knowing how it works lets you explain pauses, tune heaps, and take part in the debate.

## What is garbage?

Exactly speaking: what will never be used again. That is undecidable. So we take a safe approximation: garbage is what cannot be **reached** by following pointers from the **roots** (global variables, stacks, registers).

So leaks are still possible: a list that keeps growing, or a listener that nobody removed, is reachable, though useless.

## Reference counting

Each object counts how many pointers lead to it. At zero, free it, and lower the counts of what it pointed to.

- **Good**: memory is freed at once, and predictably. No pauses. Simple.
- **Bad**: every copy of a pointer changes a counter, which is slow with threads, as it must be atomic. And **cycles** are never freed: two objects that point to each other keep each other alive.

CPython (with an additional cycle detector), Swift, and Rust's `Rc` and `Arc` use it. A **weak** reference does not count, and breaks cycles: parents point strongly to children, and children weakly to parents.

## Tracing: mark and sweep

Start at the roots, follow all pointers, and mark what you find. Then go through the heap and free everything that is unmarked.

```c
#include <stdio.h>

enum { MAX = 16 };
typedef struct Obj { char name; int marked, used; struct Obj *ref[2]; } Obj;
static Obj heap[MAX];
static Obj *roots[2];

Obj *make(char name, Obj *a, Obj *b) {
    for (int i = 0; i < MAX; i++)
        if (!heap[i].used) {
            heap[i] = (Obj){name, 0, 1, {a, b}};
            return &heap[i];
        }
    return NULL;                       /* here a real one would collect */
}

void mark(Obj *o) {
    if (!o || o->marked) return;       /* the check also handles cycles */
    o->marked = 1;
    mark(o->ref[0]);
    mark(o->ref[1]);
}

void collect(void) {
    for (int i = 0; i < 2; i++) mark(roots[i]);
    printf("freed:");
    for (int i = 0; i < MAX; i++) {
        if (heap[i].used && !heap[i].marked) {
            printf(" %c", heap[i].name);
            heap[i].used = 0;
        }
        heap[i].marked = 0;
    }
    printf("\n");
}

int main(void) {
    Obj *a = make('a', NULL, NULL), *b = make('b', a, NULL);
    Obj *c = make('c', NULL, NULL), *d = make('d', c, NULL);
    c->ref[0] = d;                     /* c and d form a cycle */
    roots[0] = b;
    roots[1] = c;
    collect();
    roots[1] = NULL;
    collect();
    roots[0] = a;
    collect();
}
```

```output
freed:
freed: c d
freed: b
```

The cycle c–d is freed without any special effort. The cost of marking depends on what is *alive*, and that of sweeping on the size of the heap.

## Copying and compacting

Divide memory in two halves. Allocate in one by moving a pointer. When it is full, copy the *living* objects to the other half, adjust all pointers, and swap roles. The dead are not even looked at.

- Allocation costs a few instructions, as with an arena. There is no fragmentation. Neighbours end up together.
- It needs twice the memory, and must know and update every pointer. So no raw addresses may be held outside (an object can move!).

**Mark–compact** pushes the living together in place: slower, without the doubling.

## Generations

An observation that holds for most programs, the **generational hypothesis**: *most objects die young*. Temporary strings, iterators and request data live for milliseconds.

So put new objects into a small area, the **nursery** (young generation), and collect it often by copying. Little survives, so it is fast. What survives a few rounds moves to the **old generation**, which is collected rarely.

One problem: an old object may point to a young one, and we do not want to search the entire old generation. So a **write barrier**, a few instructions at each pointer write, takes note of such cases.

This is why short-lived garbage costs so little in Java or JavaScript, and why objects of "middle age" are the worst.

## Pauses

The simplest way is to **stop the world**: all threads halt during the collection. With a large heap, it can take seconds. Remedies:

- **Parallel**: several threads collect together.
- **Incremental**: in small steps.
- **Concurrent**: while the program runs. The difficulty is that the program changes pointers behind the collector's back.

The **tricolour** scheme describes it. White objects have not been seen. Grey ones have been seen, but their children have not. Black ones are finished. The danger is a black object that gets a pointer to a white one, which would then be freed although it is used. Barriers prevent this.

Go has pauses well under a millisecond and pays with throughput. Java offers a choice: Parallel (throughput), G1 (balance), ZGC and Shenandoah (pauses below a millisecond even with terabytes).

**The triangle** is throughput, pause time and memory. You get two. A GC is usually comfortable with 2 to 3 times the memory that is alive. If it is tight, it collects constantly.

## The alternative: ownership

In Rust, each value has one owner, and is freed when the owner goes out of scope. The compiler inserts the `free`. There is no run-time cost and no pause. You pay with rules that the program must satisfy, and with structures (graphs, cycles) that are awkward to express.

| | Manual | Ref. counting | Tracing GC | Ownership |
|---|---|---|---|---|
| Use after free possible | yes | no | no | no |
| Pauses | no | rare, for big structures | yes, short today | no |
| Cost | none | at each pointer copy | memory, and CPU in the background | none |
| Burden on you | all | cycles | little | the borrow checker |

## Living with a GC

- Allocate less in hot loops: reuse buffers, avoid temporary objects.
- Watch the *living* heap after full collections. If it rises constantly, there is a leak: caches without a limit, listeners, global lists.
- A **heap dump** shows who holds what. Look for the path from the root.
- Close files and connections yourself, in time. When a **finalizer** runs is unknown, and perhaps it never does.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Root | A pointer from which reachability starts |
| Mark-and-sweep | Mark what can be reached, free the rest |
| Stop-the-world | All threads pause |
| Generational, nursery | Young objects are treated separately |
| Write barrier | A few instructions at pointer writes (not the memory barrier) |
| GC pressure | So much garbage that collecting costs noticeably |
| Weak reference | One that does not keep the object alive |
| Finalizer, destructor | Code run at the end; when it is unclear, or exactly known |
| Escape analysis | Objects that do not leave a function go on the stack |

## Exercises

1. Our `mark` is recursive. What happens with a linked list of a million objects? What would you do?
2. Why is allocating in a copying collector faster than `malloc`?
3. A web server stalls for 200 ms every few minutes. How do you check whether it is the GC, and what are your options?
4. A cache maps users to sessions and "leaks". Which kind of reference, or which policy, helps?

<details><summary>Answers</summary>

1. The C stack overflows. Use an explicit stack of grey objects.
2. It moves a pointer forward. There is no list to search and no size classes.
3. Switch on the GC log and compare times. Then: allocate less, more memory, a collector with shorter pauses.
4. Weak references, or better a limit with LRU and an expiry time.

</details>

## Going deeper

- *The Garbage Collection Handbook*, Jones, Hosking and Moss.
- "A Unified Theory of Garbage Collection", Bacon, Cheng and Rajan (paper): counting and tracing are two sides of one thing.
