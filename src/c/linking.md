# Compiling, linking and loading

"Undefined reference to …", "cannot open shared object file", "works on my machine": these errors come from the steps between source code and a running program. They are easy once you know who does what.

## Four steps

```text
main.c --preprocess--> main.i --compile--> main.s --assemble--> main.o --+
util.c ------------------------------------------------------> util.o --+--link--> program
                                                                libc ---+
```

You can stop after each one:

```bash
gcc -E main.c      # preprocessed text
gcc -S main.c      # assembly
gcc -c main.c      # object file, main.o
gcc main.o util.o -o program
```

Each `.c` file is compiled **alone**, without knowledge of the others. That is why declarations are needed: "somewhere there is a function `area` that takes a double". The compiler believes you.

## Object files and symbols

An **object file** contains machine code with holes. Where it calls `area`, it cannot know the address, so it leaves a note, a **relocation**: "put the address of `area` here". It also has a **symbol table**:

```bash
nm main.o
```

```text
0000000000000000 T main        T: defined here, in the text (code) section
                 U area        U: undefined, needed from elsewhere
                 U printf
```

The **linker** collects all object files, gives each piece an address, matches the needed symbols with the defined ones, and fills the holes. Now the usual errors explain themselves:

- **undefined reference to `area`**: nobody defined it. You forgot a file or a `-l` flag, or misspelt the name.
- **multiple definition of `area`**: two files define it, often because a function body was written in a header. Mark it `static inline`, or move it to a `.c` file.

A `static` function in C is not put on the public list, so two files may each have their own.

**Name mangling.** C++ and Rust encode types and modules into symbol names, such as `_Z4aread`. That is how overloading works with a linker that knows only names. `extern "C"` turns it off, so that others can find the function.

## Libraries

A **static library** (`.a`, `.lib`) is an archive of object files. The parts you use are copied into your program.

A **dynamic**, or **shared**, **library** (`.so`, `.dylib`, `.dll`) stays a separate file, which is loaded when the program starts.

| | Static | Dynamic |
|---|---|---|
| Program size | larger | smaller |
| Memory | a copy in each program | shared between programs |
| Security fix in the library | rebuild every program | replace one file |
| Deploying | one file, runs anywhere similar | needs the right versions present |

Go and Rust link their own code statically, and containers ship everything together. Both are answers to the last row, which is known as **dependency hell**, or DLL hell.

## Loading a program

The result is in a format the kernel understands: **ELF** on Linux, **Mach-O** on macOS, **PE** on Windows. It contains sections, which you know from the memory map:

| Section | Content |
|---|---|
| `.text` | code |
| `.rodata` | constants |
| `.data` | global variables with initial values |
| `.bss` | global variables that start as zero: only the size is stored |

When you run it, the kernel maps the file into a fresh address space. If it needs shared libraries, control goes first to the **dynamic linker** (`ld.so`), which finds and maps them, fills in addresses, and then calls the startup code, which calls `main`.

Calls into a shared library go through a table of addresses, the **GOT**, by way of small stubs, the **PLT**. Often the address is looked up only at the first call (**lazy binding**).

Useful tools:

```bash
ldd ./program            # which shared libraries, and where they were found
readelf -h -l ./program  # headers and segments
strace -f ./program      # every system call it makes
```

"cannot open shared object file" means that `ld.so` did not find a library in its search paths. `LD_LIBRARY_PATH` adds a path, and an **rpath** stores one inside the program.

**LD_PRELOAD** loads your library before all others, so that your version of `malloc` or `open` wins. Profilers and some allocators use it. You can also load a library at any time while running, with `dlopen`. That is how plugins work.

```c
#include <dlfcn.h>
#include <stdio.h>

int main(void) {
    void *lib = dlopen(NULL, RTLD_NOW);      /* this program and its libraries */
    int (*say)(const char *) = (int (*)(const char *))dlsym(lib, "puts");
    if (say) say("found at run time, by name");
    dlclose(lib);
}
```

```output
found at run time, by name
```

**Position-independent code** (PIC) works at any address, because it refers to things relative to the program counter. Shared libraries need it, and ASLR does too.

## Optimising across files

If each file is compiled alone, a small function in another file cannot be **inlined**. **Link-time optimisation** (LTO) delays the final compilation until everything is known. Builds get slower and programs often 5–15% faster.

## Build tools

With many files, you want to recompile only what changed. **Make** describes this as a DAG:

```make
program: main.o util.o
	gcc main.o util.o -o program

%.o: %.c util.h
	gcc -c $< -o $@
```

"The target depends on these files. If any is newer, run the command." **Ninja** does the same faster, and **CMake** and **Meson** generate such files. Cargo, Go and Bazel follow the same idea.

**Cross-compiling** builds for another machine than the one you are on. A **target triple** names it, for example `aarch64-unknown-linux-gnu`: architecture, vendor, system, ABI.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Object file | Machine code with holes for addresses |
| Symbol | A name for a function or a variable |
| Relocation | "Fill in this address" |
| Static / dynamic linking | Copied in / loaded at start |
| ELF, Mach-O, PE | Program file formats |
| ld.so, dynamic linker | Loads shared libraries |
| Name mangling | Types encoded in symbol names |
| LTO | Optimising at link time |
| Stripped binary | One without symbols, small and hard to debug |
| FFI | Foreign function interface: calling across languages, through C conventions |
| Inlining | Replacing a call by the body of the function |

## Exercises

1. You define `int counter = 0;` in a header that two files include. What happens? How do you fix it?
2. A global array `static char buf[100000000];` does not make the program file larger. Why?
3. A binary built on a new Linux fails on an old one with "version `GLIBC_2.38' not found". What are your options?
4. Run `strace` on a program that prints one line. How many system calls happen before `write`? What are they for?

<details><summary>Answers</summary>

1. "Multiple definition". Write `extern int counter;` in the header, and the definition in exactly one `.c` file.
2. It is in `.bss`. Only its size is recorded, and the kernel supplies zero pages when they are touched.
3. Build on the oldest system you support, link statically (with musl, for example), or ship a container.
4. Typically 20 to 40: mapping libc, reading the cache of library paths, setting permissions and preparing the heap.

</details>

## Going deeper

- *Linkers and Loaders*, John Levine.
- "How to Write Shared Libraries", Ulrich Drepper.
- "A Whirlwind Tutorial on Creating Really Teensy ELF Executables for Linux" (website).
