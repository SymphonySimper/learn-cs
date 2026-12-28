# Kernel design

This part has described what kernels do. The last question is how to build one: what belongs inside, and what does not? The debate about it is a lesson in software architecture generally.

## Monolithic or micro

A **monolithic kernel** puts everything (file systems, drivers, network) into one program in kernel mode. Parts call each other directly. Linux and the BSDs are built like this.

A **microkernel** contains only what cannot be done elsewhere: address spaces, threads, and communication (IPC). Drivers and file systems are ordinary processes.

| | Monolithic | Micro |
|---|---|---|
| A driver crashes | the entire system may crash | restart the driver |
| Calling the file system | a function call | messages between processes |
| Code with full power | millions of lines | about ten thousand |
| Examples | Linux, FreeBSD | L4, seL4, QNX, Minix |

In 1992, Andrew Tanenbaum told Linus Torvalds that Linux was obsolete because it was monolithic. Torvalds answered with practical arguments. Both had a point. Linux won, partly because early microkernels such as Mach had slow IPC. The L4 family later showed that IPC can be made many times faster. QNX runs in cars and medical devices, and **seL4** has a mathematical proof that its code matches its specification.

**Hybrids** lie in between. macOS (XNU) combines Mach with BSD parts, and Windows NT has a similar mix. Linux has loadable **modules** and **eBPF**, which runs small checked programs safely within the kernel.

If this reminds you of "monolith versus microservices", you are right. It is the same trade: isolation against the cost of communication.

## Living without a net

Kernel code is different from ordinary C:

- There is no libc. No `printf`, no `malloc`: the kernel has its own `printk` and `kmalloc`.
- The stack is small, 16 KB on Linux x86-64. Deep recursion is forbidden.
- Normally no floating point, since saving those registers costs time.
- An invalid access is not a segfault but an **oops** or a **kernel panic**.
- Everything is concurrent: other cores, interrupts, preemption.
- Pointers from user space must never be trusted. Copy with checking functions, once, and use the copy.

## Never break user space

Linux has a firm rule: a program that worked must keep working with a new kernel. The interface to programs is stable for decades, even its mistakes. *Inside* the kernel, nothing is stable, and drivers outside of the source tree break all the time.

The general lesson is known as **Hyrum's law**: with enough users, every observable behaviour of your system will be relied on by somebody, whatever you promised.

## Capabilities

Unix asks "who are you?" and compares it with lists of permissions. So a program that you start may do everything that *you* may do, though it needs hardly any of it.

**Capability systems** ask "what do you hold?" A capability is a token that cannot be forged and gives a specific right to a specific object. A program without a capability for the network cannot even name it. File descriptors are a bit like that: if someone passes you one, you can use the file, even without permission to open it.

This avoids the **confused deputy**: a program with much power that is tricked into using it for someone else. seL4, Fuchsia, and WASI (the system interface of WebAssembly) are built on capabilities.

(The "Linux capabilities" of the container chapter are something else: root's power cut into pieces.)

## Write one

Writing a toy kernel is one of the most instructive projects there are. This order works:

1. Boot and print a letter to the screen or the serial port, in the emulator QEMU.
2. Handle exceptions and the timer interrupt.
3. Turn on paging, and write an allocator for frames.
4. Two threads, and switching between them. (Saving and restoring registers is about 20 lines of assembly.)
5. User mode and system calls.
6. A program loaded from an image.
7. Write a simple file system and a shell.

RISC-V is easier for this than x86, because it carries less history.

The core of a context switch is this idea: save the registers that a call must keep, change the stack pointer, restore the others, return. You return *into another thread*. The C library can do the same in user space:

```c
#include <stdio.h>
#include <ucontext.h>

static ucontext_t main_ctx, a_ctx, b_ctx;
static _Alignas(16) char stack_a[65536], stack_b[65536];

void a(void) { for (int i = 0; i < 3; i++) { printf("a%d ", i); swapcontext(&a_ctx, &b_ctx); } }
void b(void) { for (int i = 0; i < 3; i++) { printf("b%d ", i); swapcontext(&b_ctx, &a_ctx); } }

int main(void) {
    getcontext(&a_ctx);
    a_ctx.uc_stack = (stack_t){.ss_sp = stack_a, .ss_size = sizeof stack_a};
    a_ctx.uc_link = &main_ctx;                    /* where to go at the end */
    makecontext(&a_ctx, a, 0);
    getcontext(&b_ctx);
    b_ctx.uc_stack = (stack_t){.ss_sp = stack_b, .ss_size = sizeof stack_b};
    b_ctx.uc_link = &main_ctx;
    makecontext(&b_ctx, b, 0);
    swapcontext(&main_ctx, &a_ctx);
    printf("\n");
}
```

```output
a0 b0 a1 b1 a2 b2
```

Two functions, each in the middle of its own loop, taking turns in one thread. These are coroutines, or **green threads**, and the seed of Go's scheduler.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Monolithic kernel, microkernel | Everything inside / the minimum inside |
| Kernel panic, oops, BSOD | The kernel has found itself broken |
| TCB | Trusted computing base: all the code that must be right for security |
| Capability | A token that grants a right |
| Confused deputy | A powerful program tricked into misusing its power |
| eBPF | Small checked programs inside the kernel |
| ABI stability | Old binaries keep working |
| Out-of-tree | Not part of the official source code |

## Exercises

1. Why may a kernel not check a pointer from user space once and then use it several times?
2. A USB driver crashes in a monolithic kernel and in a microkernel. Follow what happens in both.
3. Your service has an undocumented field in its JSON answer, and you remove it. Which law will you meet?
4. In the coroutine example, why does each function need its own stack?

<details><summary>Answers</summary>

1. Another thread of the program can change the memory in between: TOCTOU. This is called a **double fetch** bug.
2. Monolithic: it may have overwritten anything, and the safe reaction is to stop everything. Micro: the process dies, a supervisor restarts it, and the device is briefly gone.
3. Hyrum's law.
4. The local variables and return address of the one that is paused are on its stack. The other would overwrite them.

</details>

## Going deeper

- xv6 and its free book, from MIT course 6.1810. The best next step.
- "The Tanenbaum–Torvalds Debate", an appendix of *Open Sources*.
- *Linux Kernel Development*, Robert Love.
- "seL4: Formal Verification of an OS Kernel" (paper).
