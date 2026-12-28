# Concurrency and async Rust

In the operating systems part, everything about threads was a warning. In Rust, most of these mistakes do not compile. That is called **fearless concurrency**. Deadlocks and logical races are still possible. Data races are not.

## Threads

```rust
use std::sync::{mpsc, Arc, Mutex};
use std::thread;

fn main() {
    // Scoped threads may borrow from the function around them.
    let data: Vec<u64> = (1..=1_000_000).collect();
    let total: u64 = thread::scope(|s| {
        let parts: Vec<_> = data.chunks(250_000)
            .map(|part| s.spawn(move || part.iter().sum::<u64>()))
            .collect();
        parts.into_iter().map(|t| t.join().unwrap()).sum()
    });
    println!("sum {total}");

    // Shared state: the Mutex contains the data, so you cannot forget to lock.
    let hits = Arc::new(Mutex::new(0));
    let threads: Vec<_> = (0..4).map(|_| {
        let hits = Arc::clone(&hits);
        thread::spawn(move || for _ in 0..1000 { *hits.lock().unwrap() += 1; })
    }).collect();
    for t in threads { t.join().unwrap(); }
    println!("hits {}", hits.lock().unwrap());

    // Messages: sending moves the value, so the sender cannot touch it again.
    let (tx, rx) = mpsc::channel();
    for id in 0..3 {
        let tx = tx.clone();
        thread::spawn(move || tx.send(id * 10).unwrap());
    }
    drop(tx);                                  // or the loop below never ends
    let mut got: Vec<i32> = rx.iter().collect();
    got.sort();
    println!("{got:?}");
}
```

```output
sum 500000500000
hits 4000
[0, 10, 20]
```

`Mutex<T>` *contains* the data. The only way in is `lock()`, which returns a guard, and the guard unlocks when it goes out of scope. "A lock protects data, not code" has become a type.

## Send and Sync

How does the compiler know what may cross threads? By two traits without methods:

- **`Send`**: may be *moved* to another thread. `Rc` is not, since its counter is not atomic.
- **`Sync`**: may be *shared* by reference. `RefCell` is not.

They are derived automatically from a type's parts. `thread::spawn` demands `Send`. So if you put an `Rc` into a thread, you get a compiler error in place of a corrupted counter once a month.

For data parallelism, take the crate **Rayon**: `iter()` becomes `par_iter()`, and work stealing does the rest. For lock-free queues and channels, `crossbeam`.

## Async

10,000 waiting connections should not need 10,000 threads. An `async fn` returns a **future**: a value that *describes* a computation which can pause. `.await` runs it, and hands control back while it waits.

The compiler turns each `async fn` into a state machine, an enum with one variant per `.await`, holding the variables that are still needed. So a waiting task is a small struct and not a stack.

```rust,ignore
async fn page(id: u32) -> Result<Page> {
    let user = db.user(id).await?;               // pause 1
    let posts = api.posts(user.name).await?;     // pause 2
    Ok(render(user, posts))
}
```

The interface below it is tiny:

```rust,ignore
trait Future {
    type Output;
    fn poll(self: Pin<&mut Self>, cx: &mut Context) -> Poll<Self::Output>;  // Ready(x) or Pending
}
```

**Rust's futures are lazy.** Nothing happens until somebody polls. That is the job of the **executor**. Rust's standard library contains none. **Tokio** is the usual choice. To see that there is no magic, here is one:

```rust
use std::cell::RefCell;
use std::collections::VecDeque;
use std::future::Future;
use std::pin::Pin;
use std::rc::Rc;
use std::task::{Context, Poll, Waker};

/// A future that pauses once and then continues.
struct Yield(bool);
impl Future for Yield {
    type Output = ();
    fn poll(mut self: Pin<&mut Self>, _cx: &mut Context<'_>) -> Poll<()> {
        if self.0 { return Poll::Ready(()); }
        self.0 = true;
        Poll::Pending
    }
}

async fn worker(name: &'static str, steps: u32, log: Rc<RefCell<Vec<String>>>) {
    for i in 0..steps {
        log.borrow_mut().push(format!("{name}{i}"));
        Yield(false).await;                       // let the others run
    }
}

fn main() {
    let log = Rc::new(RefCell::new(vec![]));
    let mut queue: VecDeque<Pin<Box<dyn Future<Output = ()>>>> = VecDeque::new();
    queue.push_back(Box::pin(worker("a", 3, log.clone())));
    queue.push_back(Box::pin(worker("b", 2, log.clone())));

    let mut cx = Context::from_waker(Waker::noop());
    while let Some(mut task) = queue.pop_front() {          // the executor
        if task.as_mut().poll(&mut cx).is_pending() {
            queue.push_back(task);                          // later again
        }
    }
    println!("{}", log.borrow().join(" "));
}
```

```output
a0 b0 a1 b1 a2
```

A real executor does not keep asking. The future stores the **waker** from its context, and when data arrives (epoll reports it), the waker puts the task back into the queue. So: event loop + state machines + wakers = async runtime.

**`Pin`** promises that a future will not be moved in memory any more. This is necessary because such a state machine can contain references into itself.

## Using Tokio

```rust,ignore
#[tokio::main]
async fn main() -> std::io::Result<()> {
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8080").await?;
    loop {
        let (mut socket, _) = listener.accept().await?;
        tokio::spawn(async move {                      // a task, not a thread
            let (mut r, mut w) = socket.split();
            let _ = tokio::io::copy(&mut r, &mut w).await;   // echo
        });
    }
}
```

Things that surprise people:

- **Do not block.** `std::thread::sleep`, long computations or blocking I/O stop everything on that worker thread. Use `spawn_blocking`.
- **`join!`** waits for all, and **`select!`** for the first. The losers of a `select!` are *dropped* in the middle, at an `.await`. Code that loses something in this way is not **cancellation-safe**.
- **Do not hold a lock across an `.await`** if you can avoid it.
- Two `.await`s in sequence are *sequential*. For concurrency you need `join!` or `spawn`.
- Use bounded channels, for backpressure.

## Threads or async?

| | Threads | Async |
|---|---|---|
| Heavy computation | yes (Rayon) | no |
| Up to some hundred connections | yes, simpler | possible |
| Thousands of waiting connections | no | yes |
| Timeouts and cancelling | clumsy | natural |
| Compiler errors | friendly | longer |

If you do not need async, do not use it.

## Jargon you can now read

| Term | Meaning |
|---|---|
| `Arc<Mutex<T>>` | Shared, locked data |
| Send, Sync | May be moved to, or shared with, other threads |
| Future, poll | A computation that can pause; "are you done?" |
| Executor, runtime | Runs futures: Tokio, smol |
| Waker | "Ask this task again" |
| Pin | Must not be moved in memory |
| Cancellation safety | Being dropped at an await loses nothing |
| Task | A future handed over to the runtime |

## Exercises

1. What happens if you call an `async fn` and forget `.await`?
2. Change the executor so that `a` always runs first as long as it is not finished.
3. Three services must be asked, and each takes 100 ms. How long do three `.await`s one after another take, and how long does `join!`?
4. Why is an `Rc<RefCell<…>>` allowed in our executor, but not with `tokio::spawn`?

<details><summary>Answers</summary>

1. Nothing at all. The compiler warns about an unused future.
2. Use a priority queue, or `push_front` for a. Then b starves until a is done.
3. 300 ms and 100 ms.
4. Everything runs in one thread here. Tokio may move tasks between threads, and demands `Send`.

</details>

## Going deeper

- *Rust Atomics and Locks*, Mara Bos.
- The Tokio tutorial, in which you build a small Redis.
- "Pin, Unpin, and why Rust needs them", Adam Chalmers (blog).
