# Virtual memory

Print the address of a variable in two running copies of a program and you may see the same number, although the values differ. Addresses in programs are not real. They are **virtual**, and hardware translates each one on the fly.

## The problems it solves

If programs used physical addresses directly:

- any program could read or destroy the memory of any other;
- each would have to know where the others are;
- memory would become fragmented, with no large free piece left;
- a program larger than the memory could not run.

One layer of indirection solves all four. Each process gets its own **address space**, which looks as if it owned the whole machine.

## Pages

Translating each byte separately would need a table larger than memory. So memory is cut into **pages** of 4 KB (16 KB on Apple chips). A virtual page is mapped to a physical one (a **frame**), and the position inside the page stays the same:

```text
virtual address (48 bits used)
[ page number: 36 bits               | offset: 12 bits ]
          |                                  |
     page table                              |
          v                                  v
[ frame number                       | offset          ]
physical address
```

The mapping is held in the **page table**, which the operating system fills and the CPU reads. Each entry also has flags: is it present, may it be written, may it be executed, may user mode see it, was it used, was it changed?

A flat table for \\( 2^{36} \\) pages would take 512 GB for each process. But nearly all of the space is empty. So the table is a **tree** with four levels of 512 entries. Empty regions have no branches:

```text
 47      39 38      30 29      21 20      12 11         0
[ level 4  | level 3  | level 2  | level 1  |  offset    ]
   9 bits     9 bits     9 bits     9 bits     12 bits
```

## The TLB

Now each memory access needs four more to walk the tree. That would be a disaster, so the CPU caches recent translations in the **TLB** (translation lookaside buffer). It has about 64 entries in the first level and one or two thousand in the second. With 4 KB pages, 2000 entries cover only 8 MB. Programs that jump around in gigabytes miss the TLB constantly.

**Huge pages** of 2 MB or 1 GB let one entry cover far more. Databases and virtual machines use them.

When the kernel changes a mapping, stale entries must be removed from the TLBs of all cores (a **TLB shootdown**), which is costly with many cores.

## Page faults

If a page is not present, or the access is not allowed, the CPU raises a **page fault** and jumps into the kernel, which decides:

- *The address was never valid.* The process gets a signal: **segmentation fault**. Now you know what the words mean: you used an address with no mapping, or without permission.
- *It is valid, but not there yet.* The kernel supplies the page and runs the instruction again. The program notices nothing.

The second case enables many tricks:

**Demand paging.** `malloc` of 1 GB takes no memory. The kernel only notes a promise, and gives you frames when you first touch each page. The first touch is therefore slow. It also means that a system can promise more than it has (**overcommit**). When everyone wants to cash in, Linux's **OOM killer** (out of memory) picks a process and kills it.

**Copy-on-write.** `fork` clones a process. Rather than copying gigabytes, both share the same frames, marked read-only. The first write causes a fault, and only that page is copied.

**Memory-mapped files.** `mmap` maps a file into the address space. Reading memory reads the file, page by page, when needed. Programs and libraries are loaded like this, and the pages of a shared library exist once in memory for all processes.

**Swapping.** If memory runs short, unused pages are written to disk and fetched when touched. If the working set does not fit, the machine spends its time moving pages: **thrashing**.

You can watch demand paging happen:

```c
#include <stdio.h>
#include <stdlib.h>
#include <sys/resource.h>

long faults(void) {
    struct rusage u;
    getrusage(RUSAGE_SELF, &u);
    return u.ru_minflt;
}

int main(void) {
    size_t mb = 64, size = mb << 20;
    long before = faults();
    char *p = malloc(size);
    printf("malloc of %zu MB: %ld page faults\n", mb, faults() - before);
    before = faults();
    for (size_t i = 0; i < size; i += 4096) p[i] = 1;
    printf("touching it: %ld page faults\n", faults() - before);
    free(p);
}
```

```text,sample
malloc of 64 MB: 1 page faults
touching it: 16383 page faults
```

64 MB is 16,384 pages of 4 KB. (If you see far fewer, your kernel used huge pages.)

## A map of a process

```text
high   +---------------------+
       | kernel (not visible)|
       +---------------------+
       | stack            |  |  grows down
       |                  v  |
       | mapped files, libs  |
       |                  ^  |
       | heap             |  |  grows up
       +---------------------+
       | global variables    |  .data (with values), .bss (zeros)
       | constants           |  .rodata, read-only
       | code                |  .text, read and execute
       +---------------------+
low    | unmapped            |  so that a null pointer faults
```

On Linux, `cat /proc/self/maps` shows a real one.

The lowest pages stay unmapped on purpose. So using a null pointer crashes at once instead of corrupting something quietly.

For security, no page should be both writable and executable (**W^X**), so that injected data cannot run. The positions of stack, heap and libraries are random in every run (**ASLR**, address space layout randomisation), so that attackers cannot rely on addresses.

## Reading memory numbers

- **Virtual size** (VSZ): everything promised. Often enormous and meaningless.
- **Resident set** (RSS): what is in physical memory now. It includes shared libraries.
- **Page cache**: Linux uses free memory to cache files. So "free" is always near zero, and that is good. Look at "available".

## Jargon you can now read

| Term | Meaning |
|---|---|
| MMU | Memory management unit, the hardware that translates |
| Page, frame | A piece of virtual, or physical, memory |
| TLB | The cache for translations |
| Page fault | An access that needs the kernel. *Minor*: no disk needed. *Major*: the disk was needed |
| Segfault, SIGSEGV | An invalid access |
| COW | Copy-on-write |
| mmap | Mapping files or memory into the address space |
| OOM killer | Kills a process when memory is exhausted |
| RSS | Memory really held at present |
| ASLR | Random placement of memory regions |

## Exercises

1. Two processes both print the address `0x7ffd1000` for a variable. Do they share it?
2. How large is a page table in total for a process that uses only 8 KB of code and 8 KB of stack, far apart?
3. Redis saves a snapshot by calling `fork` and letting the child write everything out. Why does that work with little memory? When does it need much?
4. Why does a program that reads one byte beyond an array usually *not* crash?

<details><summary>Answers</summary>

1. No. The same virtual address is mapped to different frames.
2. The top table, plus three lower tables for each region: 7 pages, or 28 KB.
3. Copy-on-write: the child sees the state at the time of the fork, and only pages that the parent changes meanwhile are copied. Under many writes, nearly everything gets copied.
4. Protection works per page. The next byte is most likely in the same mapped page. This is why memory bugs can hide for years.

</details>

## Going deeper

- *Operating Systems: Three Easy Pieces*, Arpaci-Dusseau. Free online, and the chapters on paging are excellent.
- *Computer Systems: A Programmer's Perspective*, chapter 9.
