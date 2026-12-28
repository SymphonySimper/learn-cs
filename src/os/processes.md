# Processes and system calls

A program is a file. A **process** is a program that is running: its memory, its registers, its open files, its identity. Run the same program twice and you have two processes.

## What belongs to a process

The kernel keeps a record for each one:

- **PID**, its number, and that of its parent;
- the **address space** (page table);
- one or more **threads**, each with registers and a stack;
- the table of file descriptors;
- user and group, which decide its permissions;
- working directory, environment variables, limits;
- its state.

```text
             picked by the scheduler
   [ready] ---------------------------> [running]
      ^    <---------------------------     |
      |          time slice is over         | waits for disk, network,
      | the event happened                  | a lock, a timer
      +------------- [blocked] <------------+
```

Most processes are blocked most of the time. That is why hundreds can share a few cores.

## fork, exec, wait

Unix creates processes in an unusual way, in two steps:

- **`fork()`** makes a copy of the calling process. It returns *twice*: 0 in the child, and the child's PID in the parent.
- **`exec()`** replaces the program in the current process with another. It does not return, unless it fails.
- **`wait()`** lets the parent wait for a child and collect its exit status.

```c
#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void) {
    int x = 1;
    fflush(stdout);
    pid_t child = fork();
    if (child < 0) return 1;
    if (child == 0) {
        x = 100;                               /* changes only the copy */
        execlp("sh", "sh", "-c", "echo hello from the child; exit 7", (char *)NULL);
        _exit(127);                            /* only if exec failed */
    }
    int status;
    waitpid(child, &status, 0);
    printf("child exited with %d, x is still %d\n", WEXITSTATUS(status), x);
}
```

```output
hello from the child
child exited with 7, x is still 1
```

Why two steps? Between them, the child can prepare its own surroundings, with ordinary code: redirect files, change directory, drop permissions. No special parameters are needed for each case. This is how a shell implements `ls > out.txt`:

1. fork;
2. in the child: open `out.txt`, and with `dup2` put it in place of descriptor 1;
3. exec `ls`, which writes to descriptor 1 and knows nothing of all this.

Copying is cheap because of copy-on-write. (Critics point out that `fork` fits badly with threads. Windows and newer calls such as `posix_spawn` do it in one step.)

A process that has ended, but whose parent has not called `wait` yet, is a **zombie**. It takes no memory, only an entry in the table. A process whose parent died is an **orphan**, and PID 1 adopts it.

## Pipes

A **pipe** is a small buffer in the kernel (64 KB on Linux) with a writing end and a reading end. `ls | wc -l` connects descriptor 1 of `ls` to descriptor 0 of `wc`:

```c
#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void) {
    int p[2];
    if (pipe(p) != 0) return 1;
    if (fork() == 0) {
        dup2(p[1], 1);                    /* stdout goes into the pipe */
        close(p[0]); close(p[1]);
        execlp("printf", "printf", "c\\nb\\na\\n", (char *)NULL);
        _exit(127);
    }
    if (fork() == 0) {
        dup2(p[0], 0);                    /* stdin comes from the pipe */
        close(p[0]); close(p[1]);
        execlp("sort", "sort", (char *)NULL);
        _exit(127);
    }
    close(p[0]); close(p[1]);             /* or sort would wait for ever */
    while (wait(NULL) > 0) {}
}
```

```output
a
b
c
```

If the pipe is full, the writer is put to sleep. If it is empty, the reader is. This is **backpressure**, and it comes for free. The reader sees the end only when *all* writing ends are closed, and that is why the parent has to close its copies.

## Ways to communicate

Processes are isolated on purpose. To work together, they need **inter-process communication** (IPC):

| Way | Good for |
|---|---|
| Pipe | a stream between relatives |
| Named pipe (FIFO) | the same with a name in the file system |
| Unix domain socket | two-way, on one machine; databases and Docker use it |
| TCP socket | across machines |
| Shared memory | the fastest; you do the synchronisation yourself |
| Signal | a tiny notification |
| Files | simple; watch out for half-written data |

## Signals

A **signal** interrupts a process with a number:

| Signal | Sent by | Default |
|---|---|---|
| `SIGINT` (2) | Ctrl+C | end |
| `SIGTERM` (15) | `kill PID` | end; "please finish" |
| `SIGKILL` (9) | `kill -9` | end, **cannot be caught** |
| `SIGSEGV` (11) | the kernel, for a bad access | end with a core dump |
| `SIGCHLD` | the kernel, when a child ends | ignored |
| `SIGHUP` (1) | closing the terminal | end; daemons use it for "reload your configuration" |
| `SIGSTOP`, `SIGCONT` | Ctrl+Z sends a cousin of the first | pause, resume |
| `SIGPIPE` | writing to a pipe that nobody reads | end |

A program can install a **handler**. It may be called at *any* moment, even in the middle of `malloc`, so it must do almost nothing. Usually it sets a flag that the main loop checks.

Well-behaved servers catch `SIGTERM`: they stop accepting, finish the running requests, and exit (**graceful shutdown**). Orchestrators such as Kubernetes send `SIGTERM`, wait 30 seconds and then send `SIGKILL`. So do not use `kill -9` first, since it gives the program no chance to clean up.

## Threads

A **thread** is a separate flow of execution *within* a process. Threads share memory and files, and each has its own stack and registers.

| | Processes | Threads |
|---|---|---|
| Memory | separate | shared |
| Creating one | about 100 µs–1 ms | about 10–30 µs |
| Communication | through the kernel | directly, with synchronisation |
| One crashes | the others live | all die |

Browsers use a process per site because of the last row and for security. Databases differ: PostgreSQL has a process per connection, MySQL a thread.

On Linux, the kernel hardly distinguishes the two. Both are "tasks", created by `clone`, which says what is to be shared. Containers grew out of the same call.

## The exit status

A process returns a number from 0 to 255. **Zero means success** and all else failure. A process killed by signal n is reported by shells as 128 + n, so 137 is 128 + 9: `SIGKILL`, in containers most often the OOM killer. And 139 is a segfault.

## Jargon you can now read

| Term | Meaning |
|---|---|
| fork, exec | Copy the process; replace its program |
| Zombie, orphan | Ended but not collected; parent is gone |
| IPC | Inter-process communication |
| Graceful shutdown | Finishing the current work before ending |
| Exit code 137, 139 | Killed (often out of memory); segfault |
| Copy-on-write | Sharing until somebody writes |
| Daemonise | Detach from the terminal and run in the background |

## Exercises

1. How many processes exist after `fork(); fork(); fork();`?
2. `ls | head -1` in a huge directory: why does `ls` not run to the end?
3. Write a tiny shell: read a line, split it at spaces, fork, exec, wait. Why must `cd` be built into the shell?
4. A container restarts repeatedly with exit code 137. What do you check first?

<details><summary>Answers</summary>

1. Eight. Each one doubles the number.
2. `head` exits after one line. The next write of `ls` to the pipe without a reader raises `SIGPIPE`, which ends it.
3. The working directory belongs to a process. If a child changed it, only the child would move.
4. The memory limit.

</details>

## Going deeper

- *Advanced Programming in the UNIX Environment*, Stevens and Rago.
- *The Linux Programming Interface*, Michael Kerrisk.
- "A fork() in the road", a paper that argues against `fork`.
