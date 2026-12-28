# Threads and synchronisation

Threads share memory. That makes them fast, and it makes them hard. This chapter covers the basic tools that keep them from destroying each other's work.

## The race

```c
#include <pthread.h>
#include <stdio.h>

static volatile long unsafe_total;
static long safe_total;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;

void *work(void *arg) {
    for (int i = 0; i < 1000000; i++) {
        unsafe_total++;                     /* load, add, store */
        pthread_mutex_lock(&lock);
        safe_total++;
        pthread_mutex_unlock(&lock);
    }
    return NULL;
}

int main(void) {
    pthread_t t[4];
    for (int i = 0; i < 4; i++) pthread_create(&t[i], NULL, work, NULL);
    for (int i = 0; i < 4; i++) pthread_join(t[i], NULL);
    printf("without lock %ld, with lock %ld\n", unsafe_total, safe_total);
}
```

```text,sample
without lock 3976705, with lock 4000000
```

A **race condition** is when the result depends on who happens to be faster. The part of the code that must not be run by two threads at once is a **critical section**.

Races hide. The window may be a few nanoseconds wide, so the code passes every test and fails in production once a week.

## Mutex

A **mutex** (mutual exclusion), or **lock**, can be held by one thread at a time. Others that want it wait.

Advice that prevents most trouble:

- **A lock protects data, not code.** Write down which lock belongs to which fields. Touch these fields *only* while holding it, reads included.
- Keep critical sections short. No network calls or disk writes inside.
- Release the lock on every path, also on errors. Languages help with this: `defer` in Go, `with` in Python, scope guards in C++ and Rust.
- Protect the whole invariant. If a transfer takes from A and gives to B, both changes belong into one critical section, or somebody will see the money vanish.

How does it work? Inside is an atomic flag. If the lock is free, a single compare-and-swap takes it, in about 20 ns, without the kernel. If it is taken, the thread asks the kernel to put it to sleep (on Linux, by a **futex**, "fast userspace mutex"), and the thread that unlocks wakes it.

A **spinlock** does not sleep but tries again in a loop. It pays only if the wait is shorter than a context switch and the holder is surely running. That is true inside the kernel, and seldom in applications. Many mutexes spin briefly and then sleep.

## Waiting for a condition

A consumer has to wait until there is something in the queue. Checking in a loop wastes the CPU. A **condition variable** lets a thread sleep until another says that something has changed:

```c
#include <pthread.h>
#include <stdio.h>

enum { CAP = 4 };
static int queue[CAP], count, head;
static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t not_empty = PTHREAD_COND_INITIALIZER;
static pthread_cond_t not_full = PTHREAD_COND_INITIALIZER;

void put(int v) {
    pthread_mutex_lock(&m);
    while (count == CAP) pthread_cond_wait(&not_full, &m);
    queue[(head + count++) % CAP] = v;
    pthread_cond_signal(&not_empty);
    pthread_mutex_unlock(&m);
}

int take(void) {
    pthread_mutex_lock(&m);
    while (count == 0) pthread_cond_wait(&not_empty, &m);
    int v = queue[head];
    head = (head + 1) % CAP;
    count--;
    pthread_cond_signal(&not_full);
    pthread_mutex_unlock(&m);
    return v;
}

void *producer(void *arg) {
    for (int i = 1; i <= 100; i++) put(i);
    put(-1);                                   /* "that was all" */
    return NULL;
}

int main(void) {
    pthread_t t;
    pthread_create(&t, NULL, producer, NULL);
    long sum = 0;
    for (int v; (v = take()) != -1;) sum += v;
    pthread_join(t, NULL);
    printf("sum %ld\n", sum);
}
```

```output
sum 5050
```

This is the **bounded buffer**, or producer–consumer queue, the most useful structure in concurrent programming. Three details matter:

- `wait` releases the lock and falls asleep *in one atomic step*, and takes it again before returning. Otherwise a signal could get lost in between.
- The condition is checked in a **`while`**, not an `if`. Another thread may have been faster, and the system may wake you for no reason (**spurious wakeup**).
- The size is **bounded**. If the consumer is too slow, the producer is held back. An unbounded queue only turns "too slow" into "out of memory".

## Other tools

A **semaphore** is a counter. `wait` takes one away and blocks at zero, `post` adds one. It limits how many may do something at the same time, for example "at most 10 downloads".

**Read–write lock**: many readers *or* one writer. It helps only if reads are frequent *and* long. For short ones, updating the reader count is itself the bottleneck.

**Barrier**: everybody waits until everybody has arrived. Common in simulations: compute step n, wait, exchange, compute step n + 1.

**Once**: run an initialisation exactly once, no matter which thread comes first.

**Atomics**: for single numbers and flags. See the chapter on multicore.

**Thread-local storage**: each thread gets its own copy, so there is nothing to protect.

## The best synchronisation is none

Choose in this order, with the best first:

1. **Do not share.** Give each thread its own part, and combine at the end.
2. **Share only what never changes.** Immutable data needs no lock.
3. **Hand over.** Send a message, and do not touch it afterwards. A queue transfers ownership.
4. **Use a lock** around a small, clear piece of state.
5. **Atomics and lock-free structures**: only if you measured that you need them, and preferably written by someone else.

## Thread-safe and reentrant

A function is **thread-safe** if several threads may call it at once. It is **reentrant** if it can be interrupted in the middle and safely called again, for example by a signal handler. A function that takes a lock may be thread-safe and not reentrant: the second call would wait for the first, which can never finish.

**Time of check to time of use** (TOCTOU) is a race between a check and the action: "if the file does not exist, create it". In between, somebody else may have created it. The cure is one atomic operation that does both, such as `open` with `O_CREAT | O_EXCL`. In databases it is the same story: `SELECT` and then `INSERT` is a race, and a unique constraint is the cure.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Critical section | Code that only one thread may be in |
| Mutex, lock | Ensures that |
| Condition variable | Sleep until something may have changed |
| Semaphore | A counter that threads can wait on |
| Futex | The kernel primitive below locks on Linux |
| Contention | Threads waiting for the same lock |
| Coarse / fine-grained locking | One big lock / many small ones |
| TOCTOU | A race between checking and using |
| Poisoned lock | A lock whose holder crashed (Rust) |
| GIL | Global interpreter lock: one lock around all of CPython |

## Exercises

1. Two threads run `if (balance >= 100) balance -= 100;` with a balance of 100. What can happen?
2. Why may a condition variable's `wait` not simply be "unlock, sleep, lock"?
3. In the program above, replace the condition variables by two semaphores.
4. A cache is read a million times per second and replaced once a minute. Which synchronisation do you choose?

<details><summary>Answers</summary>

1. Both see 100, both subtract, and the balance is −100. The check and the change need to be in one critical section.
2. Between "unlock" and "sleep", the other thread may signal. Nobody is sleeping yet, so the signal is lost, and you sleep for ever.
3. `free_slots` starts at CAP and `items` at 0. put: wait(free_slots), lock, insert, unlock, post(items). take: the mirror image.
4. Build the new version aside and then swap an atomic pointer to it. Readers take no lock. The open question is when to free the old version: with reference counting, or with RCU (next chapter).

</details>

## Going deeper

- *The Little Book of Semaphores*, Allen Downey. Free, a collection of puzzles.
- *Java Concurrency in Practice*, Brian Goetz. Worth reading even without Java.
- *Rust Atomics and Locks*, Mara Bos, in which you build your own mutex.
