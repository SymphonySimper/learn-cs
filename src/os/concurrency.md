# Deadlock, lock-free code and concurrency models

With locks you can prevent races and create new problems. This chapter covers those, the attempts to do without locks, and the larger question: how should concurrent programs be organised?

First we need a distinction. **Concurrency** means *dealing* with many things at once: tasks overlap in time, perhaps on one core. **Parallelism** means *doing* many things at once, on several cores. A single cook with three pans is concurrent. Three cooks are parallel.

## Deadlock

Thread 1 holds lock A and wants B. Thread 2 holds B and wants A. Both wait for ever.

A deadlock needs four conditions at the same time (**Coffman conditions**). Break one, and it is impossible:

| Condition | How to break it |
|---|---|
| Mutual exclusion | share nothing, or only read |
| Hold and wait | take all locks at once, or none |
| No preemption | give up after a timeout and release everything |
| Circular wait | **always take locks in the same global order** |

The last row is the practical one:

```c
#include <pthread.h>
#include <stdio.h>

typedef struct { int id; long balance; pthread_mutex_t lock; } Account;

void transfer(Account *from, Account *to, long amount) {
    if (from == to) return;
    Account *first = from->id < to->id ? from : to;      /* fixed order */
    Account *second = first == from ? to : from;
    pthread_mutex_lock(&first->lock);
    pthread_mutex_lock(&second->lock);
    from->balance -= amount;
    to->balance += amount;
    pthread_mutex_unlock(&second->lock);
    pthread_mutex_unlock(&first->lock);
}

static Account a = {1, 1000, PTHREAD_MUTEX_INITIALIZER};
static Account b = {2, 1000, PTHREAD_MUTEX_INITIALIZER};

void *there(void *x) { for (int i = 0; i < 100000; i++) transfer(&a, &b, 1); return x; }
void *back(void *x)  { for (int i = 0; i < 100000; i++) transfer(&b, &a, 1); return x; }

int main(void) {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, there, NULL);
    pthread_create(&t2, NULL, back, NULL);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    printf("%ld %ld\n", a.balance, b.balance);
}
```

```output
1000 1000
```

Without the fixed order, this program would hang sooner or later. Databases cannot dictate an order, so they do something else: they look for cycles in the "who waits for whom" graph and abort one transaction.

Relatives:

- **Livelock**: everyone is active and nobody makes progress, like two people dodging the same way in a corridor. The cure is randomness: wait for a random time.
- **Starvation**: one never gets its turn.

A deadlock can also happen with one lock, if the same thread locks it twice. It can happen in a full thread pool, if its tasks wait for other tasks in the same pool. And it can happen between two services that call each other.

## Without locks

If a thread is paused while holding a lock, everybody waits. **Lock-free** structures avoid this with atomics. The basic pattern: read the current state, compute the new one, and install it with compare-and-swap. If somebody was faster, try again.

```c
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>

struct Node { long value; struct Node *next; };
static _Atomic(struct Node *) top;

void push(long v) {
    struct Node *n = malloc(sizeof *n);
    if (!n) abort();
    n->value = v;
    n->next = atomic_load(&top);
    while (!atomic_compare_exchange_weak(&top, &n->next, n)) {}
}

void *work(void *x) { for (long i = 0; i < 50000; i++) push(1); return x; }

int main(void) {
    pthread_t t[4];
    for (int i = 0; i < 4; i++) pthread_create(&t[i], NULL, work, NULL);
    for (int i = 0; i < 4; i++) pthread_join(t[i], NULL);
    long n = 0;
    for (struct Node *p = top; p; p = p->next) n += p->value;
    printf("%ld nodes\n", n);
}
```

```output
200000 nodes
```

Pushing is easy. **Popping is not.** Suppose that you read top = A and A's next = B, and prepare to swap A for B. Meanwhile, another thread pops A and B, frees them, and pushes a new node that happens to get the old address of A. Your CAS sees A and succeeds, and installs B, which no longer exists. This is the **ABA problem**.

Behind it is the general question: when is it safe to free something that others may be reading? Answers:

- **Hazard pointers**: each thread announces what it is reading.
- **Epoch-based reclamation**: free only when all threads have moved on since then.
- **RCU** (read-copy-update), used all over Linux: readers take no lock at all. Writers make a copy, change it, and switch the pointer. The old version is freed after all readers that might see it are done.
- Garbage collection, which solves it for free.

Levels of guarantee: **obstruction-free**, **lock-free** (somebody always makes progress) and **wait-free** (everybody finishes in a bounded number of steps).

Lock-free does not mean faster. Under contention it retries, and an ordinary lock often wins. Its strength is that no paused thread can block the rest.

## Models for organising concurrency

**Shared memory with locks.** The basis. Efficient, and hard to get right in large programs, because locks **do not compose**: two correct functions, called one after another, are not atomic together.

**Message passing.** "Do not communicate by sharing memory; share memory by communicating" is the motto of Go. Each piece of state belongs to one thread, and the others send it messages.

- **CSP** (communicating sequential processes): anonymous processes and named **channels**. Go, Rust channels, Clojure's core.async.
- **Actors**: each actor has a mailbox and private state, and handles one message at a time. Erlang, Elixir and Akka work like this. Erlang adds supervisors that restart crashed actors: "let it crash".

Deadlocks are still possible (two actors waiting for each other), but data races are not.

**Event loop.** One thread, many tasks, switching only at known points. No data races in memory, no parallelism either. JavaScript, Redis, nginx within each worker.

**Async/await.** Code that looks sequential, but each `await` is a place where others may run. The compiler turns the function into a state machine. Millions of tasks fit into a few threads, because a waiting one costs only some hundreds of bytes instead of a stack.

**Green threads** (goroutines, Java's virtual threads): like threads for the programmer, but the runtime maps many of them (M) onto few kernel threads (N). They start with small stacks that grow.

| | Kernel threads | Async tasks | Green threads |
|---|---|---|---|
| Cost each | a stack, plus kernel records | hundreds of bytes | a few KB |
| Switch | 1–2 µs | about 10–100 ns | about 100–200 ns |
| Number | thousands | millions | millions |
| Downside | weight | **coloured functions**: async ones can only be awaited from async ones | needs a runtime |

**Fork–join and data parallelism.** Split the work, let many threads do their part, and join the results. `par_iter` in Rayon, OpenMP and GPUs do this. It is the right choice for pure computation.

**Software transactional memory.** Mark a block as atomic, as in a database. The runtime notices conflicts and retries. Haskell and Clojure have it.

**Structured concurrency.** Tasks may not outlive the block that started them. If one fails, its siblings are cancelled. This does for concurrency what `if` and `while` did for `goto`.

## How to choose

| Problem | Model |
|---|---|
| Heavy computation on much data | data parallelism, threads = cores |
| Thousands of connections that mostly wait | async, or green threads |
| Independent entities with state (players, devices, chats) | actors |
| A pipeline of steps | channels with bounded queues |
| A small shared map | a lock |

## Jargon you can now read

| Term | Meaning |
|---|---|
| Deadlock, livelock | Waiting for each other for ever; busy without progress |
| Lock ordering | Always taking locks in one order |
| Lock-free, wait-free | Somebody always progresses; everybody does |
| ABA problem | A value changed and changed back, unnoticed |
| RCU | Readers without locks, writers replace copies |
| Goroutine, fiber, coroutine | Light threads run by a runtime, or functions that can pause |
| M:N threading | Many light threads on few kernel threads |
| Function colouring | The split into async and ordinary functions |
| Actor | Private state plus a mailbox |

## Exercises

1. Five philosophers sit at a table with one fork between each two. Each needs both neighbouring forks to eat. All take their left fork first. What happens? Give two solutions.
2. A pool has 4 threads. Each task submits a subtask to the same pool and waits for it. When does this fail?
3. `async` code in one thread: can there be race conditions?
4. Why does retrying with a fixed delay not cure a livelock?

<details><summary>Answers</summary>

1. Deadlock: everybody holds one fork. Solutions: one philosopher takes the right fork first (which breaks the cycle), or at most four may sit down (a semaphore).
2. As soon as 4 tasks run at once: all threads are waiting, and no thread is left for the subtasks.
3. Yes. No data races, but between two `await`s the state may change: read the balance, await, write the balance.
4. Both would wait equally long and collide again. It has to be random.

</details>

## Going deeper

- *Seven Concurrency Models in Seven Weeks*, Paul Butcher.
- *The Art of Multiprocessor Programming*, Herlihy and Shavit.
- "Notes on structured concurrency, or: Go statement considered harmful", Nathaniel J. Smith.
- "What Color is Your Function?", Bob Nystrom.
