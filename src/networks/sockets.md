# Socket programming and servers

A **socket** is the operating system's end point for a network connection. In Unix it is a file descriptor like any other: `read`, `write`, `close`. This chapter builds a server and then asks how it handles 10,000 clients.

## The calls

```text
server                          client
socket()                        socket()
bind(address, port)
listen()
accept()  <---- handshake ----  connect()
read / write  <------------->   write / read
close()                         close()
```

`accept` returns a *new* socket for each client. The original one goes on listening. The **backlog** is the queue of connections that are established but not yet accepted.

In Rust, `TcpListener::bind` does the first three. In C you write them out. *Beej's Guide* shows every line.

## Partial reads

`read` returns what is there: 1 byte, or 4000. 0 means that the other side has closed. `write` may take only a part, if the send buffer is full. In Rust, `write_all` and `read_exact` contain the loops.

## Three designs for many clients

**1. One thread per connection.** Simple, straight code. Works well for some thousands. Each thread costs a stack and context switches.

**2. Thread pool.** A fixed number of threads takes connections from a queue. This limits the load, but slow clients occupy threads.

**3. Event loop.** One thread asks the kernel, "which of these 10,000 sockets has something?" and serves only those. The call is **`epoll`** on Linux, `kqueue` on macOS. This is what nginx, Redis and Node.js do. `async` in Rust gives you design 3 with the look of design 1.

Here is the heart of an event loop, with non-blocking sockets. Instead of `epoll`, it simply asks each in turn, so that it runs without additional libraries:

```rust
use std::collections::HashMap;
use std::io::{ErrorKind, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::thread;

/// A chat room: each line goes to everybody else. One thread, many clients.
fn serve(listener: TcpListener) {
    listener.set_nonblocking(true).unwrap();
    let mut clients: HashMap<u32, (TcpStream, Vec<u8>)> = HashMap::new();
    let mut next_id = 0;
    loop {
        if let Ok((s, _)) = listener.accept() {
            s.set_nonblocking(true).unwrap();
            clients.insert(next_id, (s, vec![]));
            next_id += 1;
        }
        let mut lines = vec![];
        clients.retain(|&id, (stream, buffer)| {
            let mut chunk = [0; 1024];
            match stream.read(&mut chunk) {
                Ok(0) => return false,                           // closed
                Ok(n) => buffer.extend_from_slice(&chunk[..n]),
                Err(e) if e.kind() == ErrorKind::WouldBlock => {} // nothing there now
                Err(_) => return false,
            }
            while let Some(end) = buffer.iter().position(|&b| b == b'\n') {
                lines.push((id, buffer.drain(..=end).collect::<Vec<u8>>()));
            }
            true
        });
        for (from, line) in lines {
            for (&id, (stream, _)) in clients.iter_mut() {
                if id != from { let _ = stream.write_all(&line); }
            }
        }
        thread::sleep(std::time::Duration::from_millis(1));       // epoll_wait would sleep here
    }
}

fn main() -> std::io::Result<()> {
    let listener = TcpListener::bind("127.0.0.1:0")?;
    let addr = listener.local_addr()?;
    thread::spawn(move || serve(listener));

    let mut ada = TcpStream::connect(addr)?;
    let mut bob = TcpStream::connect(addr)?;
    thread::sleep(std::time::Duration::from_millis(100));
    ada.write_all(b"hello ")?;                     // half a line
    ada.write_all(b"bob\n")?;                      // the other half
    let mut got = [0; 10];
    bob.read_exact(&mut got)?;
    print!("bob reads: {}", String::from_utf8_lossy(&got));
    Ok(())
}
```

```output
bob reads: hello bob
```

Each client has its own **buffer** for incomplete lines: that is the state that a thread would have kept on its stack. The rule of all event loops: **never block**. One slow computation makes 10,000 clients wait.

There is one weakness: `write_all` to a client that does not read. Its buffer fills up, and the write fails half-way. A real server keeps an outgoing buffer per client, with a limit, and throws out clients that are too slow.

## Which one?

- Up to some hundred connections: threads. Do not make your life harder.
- Many connections that are mostly idle (chat, notifications, proxies): async.
- Heavy computing: a thread pool of the size of the core count, behind either.

**C10K**, "10,000 connections on one machine", was a hard problem in 1999. Today, millions are possible.

## Beyond epoll

- **io_uring** (Linux): two ring buffers shared by program and kernel. You put in many requests and collect the results, with almost no system calls. It works for files too.
- **sendfile**: from file to socket without a detour through your program (**zero copy**).
- **SO_REUSEPORT**: several processes listen on the same port, and the kernel distributes.
- **DPDK, XDP**: packets past the kernel, or handled very early in it, for tens of millions per second.

## Things to get right

- **Timeouts** for connecting, reading, writing, and for the whole.
- **Limits**: number of connections, length of a message. Never allocate what a length field claims without checking.
- **`SO_REUSEADDR`**, so that a restart does not fail because of TIME_WAIT (Rust sets it on Unix).
- **Graceful shutdown**: on SIGTERM, stop accepting, finish running requests, then exit.
- File descriptors are limited (`ulimit -n`). "Too many open files" often means that connections are not being closed.
- **Unix domain sockets**: the same interface within one machine, faster, with file permissions.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Socket | End point of a connection |
| Backlog | Queue of connections waiting for `accept` |
| Non-blocking, EWOULDBLOCK | Return at once; "nothing there now" |
| Readiness / completion | "You can read now" (epoll) / "it has been read" (io_uring) |
| Reactor, proactor | Names for these two designs |
| Edge / level triggered | Report changes / report as long as it holds |
| C10K | 10,000 connections at once |
| Slow client, slow consumer | Someone who does not read fast enough |

## Exercises

1. Start the chat server on a fixed port and talk to it with `nc localhost 7000` from two terminals.
2. Rebuild it with one thread per client. What do you need for the shared list?
3. A client sends 1 GB without a line break. What happens? Fix it.
4. Why does a server with an event loop often run as one process *per core*?

<details><summary>Answers</summary>

2. `Arc<Mutex<HashMap<..>>>`, or one thread that owns the list and gets messages over a channel. The second is easier to get right.
3. The buffer grows until memory is full. Close the connection if the buffer exceeds, say, 64 KB without a line end.
4. One loop uses only one core. Processes that share nothing scale without locks.

</details>

## Going deeper

- *Beej's Guide to Network Programming*. Free online, a classic.
- *The Linux Programming Interface*, Michael Kerrisk, chapters 56–63.
- *Build Your Own Redis*, James Smith: an event loop as a project.
