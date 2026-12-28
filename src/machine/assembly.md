# Machine code and assembly

Assembly is a readable spelling of machine code, one line per instruction. You will rarely write it. Being able to *read* it lets you check what the compiler really did, understand crashes, and follow discussions about performance and security.

## Look at some

Give this function to a compiler (or paste it into godbolt.org, the **Compiler Explorer**, which you should bookmark):

```c
long sum(const long *a, long n) {
    long s = 0;
    for (long i = 0; i < n; i++) s += a[i];
    return s;
}
```

With `gcc -O1`, roughly this comes out for x86-64, in Intel syntax:

```asm
sum:
        test    rsi, rsi            ; look at n
        jle     .empty              ; n <= 0? then skip
        mov     rax, rdi            ; rax = pointer to the first element
        lea     rcx, [rdi+rsi*8]    ; rcx = pointer behind the last
        mov     edx, 0              ; s = 0
.loop:
        add     rdx, [rax]          ; s += *p
        add     rax, 8              ; p++
        cmp     rax, rcx
        jne     .loop
        mov     rax, rdx            ; the return value goes in rax
        ret
.empty:
        mov     edx, 0
        mov     rax, rdx
        ret
```

The compiler threw away `i` and walks a pointer instead. The names of variables are gone, and so are the types: `long` survives only as the number 8.

## Registers of x86-64

There are 16 general registers of 64 bits: `rax`, `rbx`, `rcx`, `rdx`, `rsi`, `rdi`, `rbp`, `rsp`, and `r8` to `r15`. Smaller names mean parts of the same register: `eax` is the lower 32 bits of `rax`, `ax` the lower 16, and `al` the lower 8. Writing to `eax` clears the upper half.

Special ones: `rsp` is the stack pointer, `rip` the program counter, and `xmm0` to `xmm15` hold floating point and vectors.

## The instructions you will see

| Instruction | Meaning |
|---|---|
| `mov a, b` | a = b (it copies, despite the name) |
| `mov a, [b]` | a = *b, a load from memory |
| `mov [a], b` | *a = b, a store |
| `lea a, [b+c*4+8]` | a = b + c·4 + 8. Address arithmetic without touching memory |
| `add`, `sub`, `imul`, `and`, `or`, `xor`, `shl` | arithmetic, result in the first operand |
| `cmp a, b` | compute a − b, keep only the flags |
| `test a, a` | the same with AND; a quick check for zero |
| `je`, `jne`, `jl`, `jg`, `jb`, `ja` | jump if equal, not equal, less, greater (signed), below, above (unsigned) |
| `cmovl a, b` | copy only if less: an `if` without a jump |
| `push`, `pop`, `call`, `ret` | stack and functions |
| `xor eax, eax` | set to 0, in fewer bytes than `mov` |
| `nop` | do nothing |

Square brackets mean "the memory at this address".

There are two spellings. **Intel syntax** puts the target first, as above. **AT&T syntax**, the default of GCC and GDB, puts it last and adds symbols: `movq (%rdi), %rax`. If you see `%`, it is AT&T.

## The same on ARM64

```asm
sum:    mov     x2, #0              // s
        cmp     x1, #0
        b.le    done
        add     x1, x0, x1, lsl #3  // end pointer
loop:   ldr     x3, [x0], #8        // load, then move the pointer by 8
        add     x2, x2, x3
        cmp     x0, x1
        b.ne    loop
done:   mov     x0, x2
        ret
```

There are 31 registers, `x0` to `x30`. Only `ldr` and `str` touch memory. Arithmetic names a separate target. The return address goes into a register (`x30`, the **link register**), as in our toy machine.

## Calling conventions

Caller and callee must agree on where arguments go. That agreement is a **calling convention**, part of the **ABI** (application binary interface). For x86-64 on Linux and macOS (System V):

- integer and pointer arguments: `rdi`, `rsi`, `rdx`, `rcx`, `r8`, `r9`, then the stack;
- floating point arguments: `xmm0` to `xmm7`;
- the return value is in `rax`, or in `xmm0`;
- a function must restore `rbx`, `rbp` and `r12`–`r15` if it uses them (**callee-saved**). All others may be destroyed by a call (**caller-saved**).

An **API** is an agreement in source code. An **ABI** is an agreement between compiled code. If a library adds a field in the middle of a struct, old source still compiles, but old *binaries* read the wrong offsets: "this breaks the ABI".

## The stack

The stack grows towards lower addresses. Each running function has a **stack frame**:

```text
higher addresses
  +----------------------+
  | caller's frame       |
  +----------------------+
  | return address       |  pushed by call
  +----------------------+
  | saved rbp, registers |
  +----------------------+
  | local variables      |
  +----------------------+ <- rsp
lower addresses
```

Making room for locals is one subtraction from `rsp`, and freeing them one addition. So stack allocation costs nearly nothing.

A debugger builds a **stack trace** by walking up these frames. A local array written past its end can overwrite the return address, so that `ret` jumps wherever an attacker wants. This is the classic **buffer overflow**, which the security part takes up.

## System calls

A user program cannot touch the disk. It must ask the kernel. On Linux x86-64: put the number of the call into `rax`, arguments into `rdi`, `rsi`, `rdx`, …, and run `syscall`. The CPU switches to kernel mode and jumps to the kernel's entry point.

```c
#include <stdio.h>

long raw_write(int fd, const char *s, long n) {
#if defined(__x86_64__)
    long result;
    __asm__ volatile("syscall"
                     : "=a"(result)                    /* out: rax */
                     : "a"(1L), "D"((long)fd), "S"(s), "d"(n)
                     : "rcx", "r11", "memory");        /* destroyed */
    return result;
#else
    return fwrite(s, 1, n, stdout);
#endif
}

int main(void) {
    raw_write(1, "hello from the kernel\n", 22);
}
```

```output
hello from the kernel
```

This is all that `printf` does in the end. The `__asm__` block is **inline assembly**: the lists tell the compiler what goes in, what comes out, and what gets destroyed.

## Reading compiled code

```bash
gcc -O2 -S -masm=intel sum.c -o -
```

```bash
objdump -d -M intel --no-show-raw-insn ./program | less
```

Patterns to recognise:

- `lea eax, [rdi+rdi*2]` is a multiplication by 3.
- `imul` by a huge strange constant, then a shift: a division by a constant.
- A loop body repeated four times: the loop was **unrolled**.
- Registers `xmm` or `ymm` with instructions like `paddd`: the loop was **vectorised**.
- `jmp` at the end instead of `call` and `ret`: a **tail call**.
- `call __stack_chk_fail`: a check for stack overflows.
- `ud2`: "this can never be reached". If the program gets there, you had undefined behaviour.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Assembler, disassembler | Text to machine code, and back |
| Mnemonic | The readable name of an instruction |
| Calling convention | Where arguments and results go |
| ABI | The agreement between compiled parts |
| Stack frame | A function call's part of the stack |
| Prologue, epilogue | The code that sets up and removes a frame |
| Leaf function | One that calls no other |
| Intrinsic | A function in C that becomes one specific instruction |
| Hot loop | The loop where the program spends its time |

## Exercises

1. What does `lea rax, [rdi+rdi*4]` followed by `add rax, rax` compute?
2. Put `int f(int x) { return x / 8; }` into Compiler Explorer. Why is it more than a shift? What changes with `unsigned`?
3. Why must a called function not destroy `rbx`?
4. Write the C code for: `cmp edi, esi` / `mov eax, esi` / `cmovge eax, edi` / `ret`.

<details><summary>Answers</summary>

1. x · 10.
2. A shift rounds down, but C division rounds towards zero, so −1 / 8 must be 0 and not −1. The compiler adds 7 to negative numbers first. For unsigned values, a single shift is enough.
3. The convention says that it survives calls, so the caller may keep a value there.
4. `int max(int a, int b) { return a >= b ? a : b; }`.

</details>

## Going deeper

- Compiler Explorer, godbolt.org. Paste code and watch.
- *Computer Systems: A Programmer's Perspective*, chapter 3.
- Agner Fog's optimisation manuals, the reference on how x86 behaves.
