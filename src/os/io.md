# Blocking, polling and asynchronous I/O

A server has 10,000 open connections, and at any moment nearly all are silent. How does one program wait for all of them? This question, the **C10K problem** of the late 1990s, shaped nginx, Node.js, Redis, and every async runtime.

## Blocking

By default, `read` on a socket without data puts the thread to sleep until something arrives. This is simple to program: one thread per connection, and the code reads from top to bottom.

The cost is one thread for each connection: memory for its stack, and switches. This works well for a few thousand connections. It is still the right choice for many programs.

## Non-blocking

With the flag `O_NONBLOCK`, `read` returns at once with the error `EAGAIN` ("try again later") if nothing is there. Asking all 10,000 connections in a loop would keep a core busy for nothing. So you need a way to ask: *which of these are ready?*

## Readiness: select, poll, epoll

**`select`** and **`poll`** take a list of descriptors and sleep until at least one is ready. The list is passed and scanned at each call, so the cost grows with the number of *all* connections.

**`epoll`** (Linux) and **`kqueue`** (macOS, BSD) keep the list inside the kernel. You register each descriptor once, and each call returns only the *ready* ones. The cost grows with the activity, not with the number of connections.

```c
#include <stdio.h>
#include <sys/epoll.h>
#include <unistd.h>

int main(void) {
    int p[3][2], ep = epoll_create1(0);
    for (int i = 0; i < 3; i++) {
        if (pipe(p[i]) != 0) return 1;
        struct epoll_event ev = {.events = EPOLLIN, .data.fd = i};
        epoll_ctl(ep, EPOLL_CTL_ADD, p[i][0], &ev);      /* register once */
    }
    if (write(p[1][1], "hello", 5) != 5) return 1;       /* only pipe 1 has data */

    struct epoll_event ready[8];
    int n = epoll_wait(ep, ready, 8, 1000);              /* sleep until ready */
    for (int i = 0; i < n; i++) {
        char buf[16] = {0};
        int which = ready[i].data.fd;
        ssize_t got = read(p[which][0], buf, sizeof buf - 1);
        printf("pipe %d is ready: %zd bytes, \"%s\"\n", which, got, buf);
    }
}
```

```output
pipe 1 is ready: 5 bytes, "hello"
```

**Level-triggered** (the default) means "tell me as long as data is there". **Edge-triggered** means "tell me once, when new data arrives". Then you must read until `EAGAIN`, or the rest will lie there unnoticed.

## The event loop

Put `epoll_wait` in a loop and call a function for each ready descriptor, and you have an **event loop** (the **reactor** pattern):

```text
for ever:
    events = wait for ready descriptors, or the next timer
    for each event:
        run its handler      <- must be short and must never block!
```

A single thread serves thousands of connections without locks. The weak point is the comment: one slow handler stops everybody.

The program must also remember for each connection where it was: a **state machine**, "have read half of the header". Writing that by hand is tedious (**callback hell**). `async`/`await` is the compiler doing it for you.

## Completion: io_uring

Readiness does not work for ordinary files. The kernel always calls them "ready", and then `read` blocks on the disk. Event loops therefore use a thread pool for files.

The other model is **completion**: "do this, and tell me when it is *done*". Windows has had it for long (IOCP). Linux has **io_uring** since 2019: two ring buffers shared between the program and the kernel, one for requests and one for results. You recognise the design from network cards. Many operations need just one system call, or even none.

| Model | You ask | Examples |
|---|---|---|
| Readiness (reactor) | "tell me when I *can* read" | epoll, kqueue |
| Completion (proactor) | "read into this buffer, and tell me when finished" | io_uring, IOCP |

(io_uring had several security holes in its first years, so some platforms switch it off.)

## Buffers and copies

Sending a file over the network in the simple way copies the data four times: disk → page cache → your buffer → socket buffer → network card. `sendfile` lets the kernel pass it on directly (**zero-copy**).

Buffering in your own program reduces system calls. But buffered data gets lost in a crash and appears late, so know when to `flush`. `stdout` is flushed at each line if it is a terminal, and only when several KB are full if it is a pipe. That is why the output of your program appears late in `| grep`.

## Partial results

The most common beginner's bug in network code: `read` may return *less* than you asked for, and `write` may write less than you gave it. Both are normal. A loop is needed:

```c
#include <errno.h>
#include <stdio.h>
#include <unistd.h>

int write_all(int fd, const char *p, size_t n) {
    while (n > 0) {
        ssize_t w = write(fd, p, n);
        if (w < 0) {
            if (errno == EINTR) continue;     /* interrupted by a signal */
            return -1;
        }
        p += w;
        n -= w;
    }
    return 0;
}

int main(void) { return write_all(1, "all of it\n", 10); }
```

```output
all of it
```

A return value of 0 from `read` means that the other side has closed.

## Which one?

- Few connections, or simple code matters: blocking threads.
- Many connections, mostly waiting: an event loop or an async runtime (Tokio, asyncio, Node), or a language with green threads (Go, Java 21).
- Heavy computing: threads, one per core. Async does not help at all.
- Mixed: an async front, and a thread pool for computing.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Blocking call | One that puts the thread to sleep until finished |
| Multiplexing | Watching many descriptors with one thread |
| epoll, kqueue, IOCP, io_uring | The interfaces of the systems for it |
| Event loop, reactor | Wait for events, run handlers, repeat |
| Edge / level triggered | Told once about a change / as long as it holds |
| Backpressure | Making a fast sender wait for a slow receiver |
| Zero-copy | Data moves without passing through your buffers |
| Thundering herd | Many sleepers woken for one event |

## Exercises

1. In an event loop, a handler computes a password hash for 200 ms. What do the other 5000 clients notice? What is the fix?
2. A client connects and sends one byte per minute. What does this cost a server with a thread per connection, and one with an event loop? How do you defend either?
3. Extend the epoll example to a server that sends back what each client sends. You will need the chapter on sockets.

<details><summary>Answers</summary>

1. They all freeze for 200 ms. Hand the hash to a thread pool, and let the loop continue when the result is there.
2. A whole thread, or a few hundred bytes. This attack is called **Slowloris**. Defend with timeouts and a limit of connections per address.

</details>

## Going deeper

- "The C10K problem", Dan Kegel (website, 1999).
- "Lord of the io_uring" (website), a guided tour.
- "What the heck is the event loop anyway?", a talk by Philip Roberts.
