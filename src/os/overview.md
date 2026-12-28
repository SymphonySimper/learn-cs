# What an operating system does

You could write programs without an operating system. Each would need its own driver for each disk, screen and network card, and only one could run at a time. An **operating system** (OS) is the program that saves everyone this trouble.

It has three roles:

- **Illusionist.** Each program seems to have its own CPU and its own memory. Messy devices become clean *files* and *sockets*.
- **Referee.** Programs share the machine without harming each other, even when buggy or hostile.
- **Glue.** Common services: storage, communication, permissions.

## Kernel and user space

The **kernel** is the part that runs in the CPU's privileged mode. It may do anything. Everything else, including your shell, browser and most services of the "operating system", runs in **user space** and has no direct access to hardware.

```text
 +--------------------------------------------------+
 | your program | browser | shell | database         |  user space
 +--------------------------------------------------+
 | libc: printf, malloc, fopen                      |
 +==================== system calls ================+
 | processes | memory | file systems | network      |  kernel
 | drivers                                          |
 +--------------------------------------------------+
 | CPU, memory, disks, network cards                |  hardware
 +--------------------------------------------------+
```

The only doors between them are **system calls** (deliberate), **exceptions** (a mistake) and **interrupts** (a device). Going through costs 50 to several hundred nanoseconds, which is much more than a function call. That is why libraries **buffer**: `printf` collects text and makes one `write` for many calls.

A program that does nothing special never enters the kernel. While it computes, the OS is *not running at all*. It gets control back only through one of the three doors. The timer interrupt makes sure of it.

## Mechanism and policy

A useful distinction: a **mechanism** is how something can be done ("switch from one process to another"), and a **policy** is the decision ("to which one?"). Good systems keep them apart, so that the policy can change. Look for this in any design that you review.

## Everything is a file

Unix has one simple interface for nearly everything: `open`, `read`, `write`, `close`. A program that reads from a file works just as well with a terminal, a pipe, a network connection or a device.

Opening gives you a **file descriptor**, a small integer. It is an index into a table that the kernel keeps for your process:

| Number | Name | Default |
|---|---|---|
| 0 | stdin | keyboard |
| 1 | stdout | screen |
| 2 | stderr | screen |

```c
#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>

int main(void) {
    int a = open("/dev/null", O_RDONLY);
    int b = open("/dev/zero", O_RDONLY);
    close(a);
    int c = open("/dev/null", O_RDONLY);       /* the lowest free number */
    char buf[4] = "abc";
    ssize_t n = read(b, buf, 4);
    printf("%d %d %d, read %zd zero bytes, first is %d\n", a, b, c, n, buf[0]);
}
```

```output
3 4 3, read 4 zero bytes, first is 0
```

"Too many open files" means that this table is full. Usually the program forgot to `close` its files.

Linux goes further: `/proc` and `/sys` show the kernel's own state as files. Tools such as `ps` and `top` only read `/proc`.

## Families

- **Unix** began at Bell Labs in 1969. Its ideas (files as streams of bytes, small tools, pipes, processes made by `fork`) are in nearly all systems today.
- **POSIX** is the standard describing the Unix interface.
- **Linux** is a kernel, written from 1991. Together with user-space tools it forms a **distribution**: Debian, Fedora, NixOS, Android.
- **macOS and iOS** build on Darwin, which has roots in BSD Unix and Mach.
- **Windows** has its own design, with handles instead of file descriptors.

## Reading the manual

`man 2 open` shows the system call, and `man 3 printf` the library function. The number is the section. When people write `open(2)`, they mean this. The manual pages are precise. Read the parts "RETURN VALUE" and "ERRORS" of every call that you use.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Kernel, user space (userland) | The privileged part, and everything else |
| System call, syscall | A request to the kernel |
| Ring 0, ring 3 | x86 names for kernel mode and user mode |
| Context switch | Changing from one thread to another |
| File descriptor, fd | A number for an open file, socket or pipe |
| POSIX | The standard Unix interface |
| Daemon | A process that runs in the background |
| Policy / mechanism | What to decide / how to do it |

## Exercises

1. Which of these need the kernel: adding two numbers, reading a file, `strlen`, getting more memory, `sin(x)`, sending a packet?
2. Why is reading a file byte by byte with `read(fd, &c, 1)` slow, and `getchar()` not?
3. A process is in an endless loop. Who takes the CPU away from it, and how?

<details><summary>Answers</summary>

1. The file, the memory (when the allocator has none left) and the packet.
2. Each `read` is a system call. `getchar` takes bytes from a buffer that is filled with several kilobytes at once.
3. The timer interrupt enters the kernel, and its scheduler picks another process.

</details>

## Going deeper

- *Operating Systems: Three Easy Pieces*, Remzi and Andrea Arpaci-Dusseau. Free, clear, and even funny. The companion for this whole part.
- xv6, a small teaching Unix from MIT, about 10,000 lines that you can read completely.
