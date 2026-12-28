# Projects to build

Reading gives you the map. Building gives you the territory. You've understood something when you have written it, it was wrong, and you've found out why.

Choose something that you *want* to have. Don't look at anybody's solution until you're stuck for a day. **Finished and small beats large and begun.**

The times are for evenings and weekends, and only rough.

## Level 1: a weekend

| Project | What you learn | Part |
|---|---|---|
| **`wc`, `grep`, `xxd`** in C | files, buffers, bytes | C |
| **Hash map** with growth, compared with the standard one | memory, collisions, measuring | algorithms |
| **CHIP-8 emulator** | what a CPU does; the best first emulator | machine |
| **Shell** with pipes and redirection | `fork`, `exec`, file descriptors | operating systems |
| **JSON parser** | grammars, errors with a position | theory |
| **Snake or Tetris** in the terminal | loop, input, state | games |
| **Port scanner** for *your own* computer | sockets, timeouts, concurrency | networks |
| **Mandelbrot**: simple → SIMD → threads → GPU | the same thing at four speeds | performance |

## Level 2: a few weeks

| Project | What you learn | Done when |
|---|---|---|
| **HTTP server** from sockets | protocols, `epoll`, security | your website runs on it |
| **Redis clone** | protocol, event loop, persistence | the real `redis-cli` can talk to it |
| **Git clone** | content-addressed storage | real `git` can read your repository |
| **Language with interpreter**, then bytecode | scanner, parser, VM, garbage collector | your own Snake runs in it |
| **Memory allocator** | fragmentation, alignment, threads | a real program runs with it via `LD_PRELOAD` |
| **Ray tracer** | geometry, chance, optimising | a picture you hang on the wall |
| **Software rasteriser** | the whole graphics pipeline | a textured, turning model |
| **DNS resolver** | binary protocols, UDP, recursion | it's your computer's DNS for a day |
| **Text editor** | gap buffer or rope, undo, terminal | you use it to write its own code |
| **2D physics engine** | integration, collisions, solvers | a stack of ten boxes stands still |

## Level 3: months

| Project | What you learn | Done when |
|---|---|---|
| **Database**: B-tree → pages → WAL → SQL → transactions | nearly everything | it survives `kill -9` in the middle of a write |
| **Operating system** (`xv6` exercises, or from zero in Rust) | interrupts, paging, scheduling | two programs run at the same time |
| **Raft key–value store** | consensus, partial failure | it survives your own random network failures |
| **Compiler** to x86-64, ARM or Wasm | optimisation, register allocation | it compiles itself |
| **Game Boy emulator** | timing, hardware, patience | Tetris runs, with sound |
| **TCP/IP stack** in user space | retransmission, congestion | `curl` downloads something through it |
| **GPT from scratch**, with your own backpropagation on the GPU | the whole ML stack | it writes stories |
| **Multiplayer game** with prediction and rollback | networks, determinism | playable at 150 ms latency |
| **3D engine** with Vulkan or `wgpu` | the modern GPU | one small, *finished* game |
| **Browser**: HTML → CSS → layout → drawing | everything about the web | it shows this book legibly |

## Together: one large thread

If you want *one* project that goes through the whole book, build a small **chat service like it's 1999, and grow it up**:

1. TCP server in C, everyone sees everything.
2. Write the same in Rust, with `epoll` or `tokio`.
3. A protocol of its own, with versions.
4. History in your own append-only file, then in SQLite, then in Postgres.
5. Add a web interface with WebSocket.
6. Registration, sessions, passwords. Then attack it yourself.
7. Add end-to-end encryption.
8. Three servers with a load balancer. What breaks now?
9. Replicated log with Raft.
10. Search with your own inverted index.
11. Metrics, load test, limits. Deploy it by code.
12. A bot that summarises, with RAG over the history.

After that, you've touched nearly every part of this book, and you know *why* each piece exists, because you've lived without it.

## How to stick with it

- **A thin thread first.** From end to end, ugly, on the first day. Then thicken it.
- **Write tests against the original**: `redis-cli`, `curl`, `git` don't lie.
- **Keep a log**: date, what I tried, what I learned. Three lines.
- **Measure**, estimate beforehand.
- **Write about it** when you've finished. If you can explain it, you know it.
- **Stopping is allowed**, if you've learned what you wanted. Half the projects of all good programmers are unfinished.
- **Don't let anyone take the difficult part from you**, not even an AI. The difficult part is what you came for. Have it *check* what you've written.

## Guided

- **Build Your Own X** (GitHub): a huge collection of instructions.
- **CodeCrafters**: Redis, Git, Docker etc. with automatic tests.
- **Nand2Tetris**: from the logic gate to the operating system. The best course there is for the big picture.
- **Crafting Interpreters**, **Ray Tracing in One Weekend**, **Writing an OS in Rust**, **xv6 / MIT 6.1810**, **MIT 6.5840** (distributed systems), **CMU 15-445** (databases): all free, all with real exercises.
- **Advent of Code**: small puzzles, every December.
- **Protohackers**: network servers against a real tester.
