# Buses, interrupts and devices

A CPU alone can only compute. This chapter shows how it talks to the rest: how a key press gets in and a network packet gets out.

## How parts are connected

A **bus** is a shared set of wires with rules about who may talk when. Modern machines mostly use direct point-to-point links with switches between them, and the name has stayed.

| Link | Connects | Speed, roughly |
|---|---|---|
| Memory channel (DDR5) | CPU and RAM | 40 GB/s per channel |
| **PCI Express** (PCIe) 5.0 x16 | graphics cards, SSDs, network cards | 60 GB/s |
| **USB** | everything outside | up to 5–10 GB/s |
| **I²C**, **SPI** | sensors and small chips on a board | KB/s to MB/s |

PCIe consists of **lanes**. x4 means four of them, and each generation doubles the speed per lane. When you plug something in, the system **enumerates** the bus: it asks each device who made it and what it is, assigns it address ranges, and loads a matching driver.

## Three ways to talk to a device

**Registers.** A device has control and status registers that appear at special physical addresses (**memory-mapped I/O**). Writing 1 to some address may mean "start". These accesses must not be cached or reordered, so the pages are marked specially, and C code uses `volatile`.

**Polling or interrupts.** How does the CPU learn that something is finished? It can keep asking (**polling**): quick to react, but the CPU is busy. Or the device can send an **interrupt**.

**DMA** means direct memory access. If the CPU had to copy each byte itself, it would do nothing else. Instead, it tells the device "put the data at this address, and call me when you are done". The device writes to memory on its own.

Since a device with DMA could write anywhere, an **IOMMU** gives devices virtual addresses too. This protects the system against broken or malicious hardware.

## The life of an interrupt

1. The device signals. The CPU finishes its present instruction.
2. It saves the program counter and flags, switches to kernel mode, and looks up the handler in a table (the **interrupt vector table**).
3. The handler does only the most urgent work, perhaps moving data out of a small buffer. Other interrupts may be blocked meanwhile, so it must be quick.
4. The rest is scheduled for later. Linux calls this second part **softirq**, tasklet or workqueue (the "bottom half").
5. A thread that was waiting for the data is marked as ready to run.

Two relatives use the same mechanism. **Exceptions** are caused by the running instruction itself: division by zero, page fault. **System calls** are deliberate. All three are ways into the kernel.

The **timer interrupt** deserves special mention. It fires perhaps 250 times a second, whatever the program is doing. Without it, a program in an endless loop would keep the CPU for ever. With it, the kernel always gets control back. Multitasking depends on it.

## Ring buffers

Fast devices and the kernel communicate through **ring buffers** in shared memory:

```text
          consumer reads here      producer writes here
                 v                        v
   [ free | free | full | full | full | free | free | free ]
                 tail                     head
```

The producer writes and moves the head, and the consumer reads and moves the tail. Each writes only its own index, so no lock is needed. The kernel puts empty buffers into the ring, the network card fills them by DMA. If the kernel is too slow, the ring runs full and packets are **dropped**.

```c
#include <stdatomic.h>
#include <stdio.h>

enum { SIZE = 8 };                       /* a power of two */
struct Ring {
    int slot[SIZE];
    _Alignas(64) atomic_uint head;       /* written by the producer only */
    _Alignas(64) atomic_uint tail;       /* written by the consumer only */
};

int push(struct Ring *r, int v) {
    unsigned h = atomic_load_explicit(&r->head, memory_order_relaxed);
    unsigned t = atomic_load_explicit(&r->tail, memory_order_acquire);
    if (h - t == SIZE) return 0;                      /* full */
    r->slot[h % SIZE] = v;
    atomic_store_explicit(&r->head, h + 1, memory_order_release);
    return 1;
}

int pop(struct Ring *r, int *v) {
    unsigned t = atomic_load_explicit(&r->tail, memory_order_relaxed);
    unsigned h = atomic_load_explicit(&r->head, memory_order_acquire);
    if (h == t) return 0;                             /* empty */
    *v = r->slot[t % SIZE];
    atomic_store_explicit(&r->tail, t + 1, memory_order_release);
    return 1;
}

int main(void) {
    static struct Ring r;
    int pushed = 0, v;
    while (push(&r, pushed * 10)) pushed++;
    printf("%d fit\n", pushed);
    pop(&r, &v);
    pop(&r, &v);
    printf("second out: %d, room again: %d\n", v, push(&r, 99));
}
```

```output
8 fit
second out: 10, room again: 1
```

Three ideas from earlier chapters are at work here: acquire and release to publish data, 64-byte alignment against false sharing, and unsigned wraparound, which makes `h - t` correct even after the counters overflow. This is a **single-producer, single-consumer** (SPSC) queue, found in audio software, trading systems and drivers.

## Interrupts under load

At ten million packets per second, one interrupt for each would leave no time for work (**interrupt storm**, or livelock). Solutions:

- **Coalescing**: the device collects events and interrupts once for many. This gives more throughput, but a little more latency.
- **Hybrid** (NAPI in Linux): the first packet interrupts, and then the kernel polls until the ring is empty.
- **Kernel bypass** (DPDK, SPDK): a program polls the device directly and never enters the kernel. This is for the most extreme needs.

## Drivers

A **driver** is the code that knows one device and offers the kernel a general interface, such as "block device" or "network interface". Most of the Linux source code is drivers. They run in kernel mode, so a bug in one can bring down everything. That is why there are efforts to write them in Rust, or to run them in user mode.

## Following a key press

1. The keyboard's small processor scans a grid of switches, ignores the bouncing of the contact for a few milliseconds (**debouncing**), and prepares a report.
2. The USB controller asks the keyboard for news up to 1000 times per second (USB devices never speak first).
3. The controller writes the report into memory by DMA and raises an interrupt.
4. The driver turns the **scan code** (which key) into an event.
5. The window system gives it to the program in focus, and the layout turns the key into a character.
6. The program changes its state, draws, and the display shows it at the next refresh.

From finger to screen this takes 30 to 100 ms on most systems. Hardly any of it is computing. It is mostly waiting for the next scan, poll, frame and refresh.

## Jargon you can now read

| Term | Meaning |
|---|---|
| DMA | Devices reading and writing memory by themselves |
| IRQ | Interrupt request |
| ISR, handler | The code that runs on an interrupt |
| Top half / bottom half | The urgent part / the deferred part |
| Ring buffer | A fixed array used in a circle |
| Backpressure | Slowing down the producer when the consumer cannot keep up |
| Zero-copy | Passing data on without copying it |
| Kernel bypass | Talking to the device without the kernel |
| IOMMU | Virtual memory for devices |

## Exercises

1. A network card receives 1.25 GB/s. How often would it interrupt at one interrupt per 1500-byte packet? How many cycles at 4 GHz are there between two?
2. Why must the size of the ring be a power of two for the index arithmetic above to stay right?
3. When is polling better than interrupts?

<details><summary>Answers</summary>

1. About 833,000 times per second, so 4800 cycles. One cache miss costs 300 or more, so the budget is tight.
2. The counters wrap at \\( 2^{32} \\). If SIZE divides \\( 2^{32} \\), then `h % SIZE` goes on smoothly over the wrap. Otherwise the position would jump.
3. If events are so frequent that you nearly always find something, or if the lowest latency matters more than a wasted core.

</details>

## Going deeper

- *Linux Device Drivers*, Corbet, Rubini and Kroah-Hartman. Old in its details, good in its ideas. Free online.
- "Computer latency: 1977–2017", Dan Luu (blog).
