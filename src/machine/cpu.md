# A CPU from scratch

We have arithmetic, registers and memory. Connect them in a loop and you have a computer. This chapter builds one, in C, that you can hold in your head completely.

## The stored-program idea

Early computers were rewired for each task. The decisive idea of the 1940s was to encode the instructions *as numbers* and keep them in the same memory as the data. Then a new program is only new data. It also means that a program can load, create or modify programs: compilers, operating systems, and viruses too.

This is the **von Neumann architecture**. Its weak point is that instructions and data share the road to memory: the **von Neumann bottleneck**. Much of the next chapters is about widening that road.

## The loop

A CPU does one thing for ever:

1. **Fetch** the instruction at the address in the **program counter** (PC).
2. **Decode** it: which operation, on which registers?
3. **Execute** it.
4. Store the result, and move the PC to the next instruction.

A jump is only an instruction that writes to the PC. An `if` is a jump that depends on a flag. A loop is a jump backwards. A function call saves the PC and then jumps. There is nothing else.

## Our machine

Let us design an instruction set. There are 8 registers, `r0` to `r7`, and each instruction is 32 bits:

```text
 31      24 23  20 19  16 15                 0
[ opcode   |  a   |  b   |     immediate      ]
```

| Opcode | Text | Effect |
|---|---|---|
| 0 | `halt` | stop |
| 1 | `li a, n` | a = n (load immediate) |
| 2 | `add a, b` | a = a + b |
| 3 | `sub a, b` | a = a − b |
| 4 | `load a, b, n` | a = memory[b + n] |
| 5 | `store a, b, n` | memory[b + n] = a |
| 6 | `jnz a, n` | if a ≠ 0, jump to n |
| 7 | `out a` | print a |
| 8 | `call n` | r7 = PC, jump to n |
| 9 | `ret` | jump to r7 |

An **immediate** is a number stored inside the instruction itself.

```c
#include <stdint.h>
#include <stdio.h>

enum { HALT, LI, ADD, SUB, LOAD, STORE, JNZ, OUT, CALL, RET };

#define I(op, a, b, imm) ((uint32_t)(op) << 24 | (a) << 20 | (b) << 16 | (uint16_t)(imm))

uint32_t memory[256];

long run(void) {
    uint32_t r[8] = {0}, pc = 0;
    long cycles = 0;
    for (;;) {
        uint32_t ins = memory[pc++ & 255];              /* fetch  */
        int op = ins >> 24, a = ins >> 20 & 7, b = ins >> 16 & 7;
        int32_t imm = (int16_t)ins;                     /* decode, sign-extend */
        cycles++;
        switch (op) {                                   /* execute */
        case HALT:  return cycles;
        case LI:    r[a] = imm; break;
        case ADD:   r[a] += r[b]; break;
        case SUB:   r[a] -= r[b]; break;
        case LOAD:  r[a] = memory[(r[b] + imm) & 255]; break;
        case STORE: memory[(r[b] + imm) & 255] = r[a]; break;
        case JNZ:   if (r[a]) pc = imm; break;
        case OUT:   printf("%u\n", r[a]); break;
        case CALL:  r[7] = pc; pc = imm; break;
        case RET:   pc = r[7]; break;
        }
    }
}

int main(void) {
    /* total = 0; for (i = 5; i != 0; i--) total += data[i - 1]; */
    uint32_t program[] = {
        I(LI, 0, 0, 0),        /* 0: r0 = total          */
        I(LI, 1, 0, 5),        /* 1: r1 = i              */
        I(LI, 2, 0, 1),        /* 2: r2 = 1              */
        I(LOAD, 3, 1, 99),     /* 3: r3 = memory[i + 99] */
        I(ADD, 0, 3, 0),       /* 4: total += r3         */
        I(SUB, 1, 2, 0),       /* 5: i -= 1              */
        I(JNZ, 1, 0, 3),       /* 6: if (i) goto 3       */
        I(OUT, 0, 0, 0),       /* 7: print total         */
        I(HALT, 0, 0, 0),
    };
    uint32_t data[] = {3, 1, 4, 1, 5};
    for (int i = 0; i < 9; i++) memory[i] = program[i];
    for (int i = 0; i < 5; i++) memory[100 + i] = data[i];
    printf("instruction 4 is the number 0x%08x\n", memory[4]);
    long cycles = run();
    printf("%ld cycles\n", cycles);
}
```

```output
instruction 4 is the number 0x02030000
14
25 cycles
```

This is an **emulator**: a program that pretends to be a machine. Emulators of old game consoles are this loop with more cases, plus a screen and sound. Writing one for the **CHIP-8** (about 35 instructions) is an excellent weekend project.

In hardware, there is no `switch`. All circuits compute at the same time, and the opcode bits control multiplexers that choose which result is written back.

## What our machine lacks

**Calls inside calls.** `call` overwrites `r7`, so a function that calls another loses its way back. The fix is a **stack** in memory. By agreement one register, the **stack pointer**, marks its top. Each call pushes the return address and each return pops it. Recursion works because every call gets its own piece.

**Talking to the world.** A keyboard or a disk appears as special memory addresses (**memory-mapped I/O**): writing to such an address sends something to a device.

**Interrupts.** Asking the keyboard "anything new?" in a loop (**polling**) wastes time. With an **interrupt**, the device raises a wire. The CPU finishes its instruction, saves the PC, and jumps to a **handler** at an agreed place. Then it goes on as if nothing had happened.

**Protection.** Any program here can overwrite any memory. Real CPUs have at least two **privilege levels**: **kernel mode** may do everything, and **user mode** may not touch devices or the memory of others. The operating system stands on this.

## Instruction sets

The **instruction set architecture** (ISA) is the contract between hardware and software: the instructions, registers and rules. The **microarchitecture** is one implementation of it. Intel and AMD build very different chips that run the same x86-64 programs.

| ISA | Where | Style |
|---|---|---|
| **x86-64** (AMD64) | PCs, servers | CISC, instructions of 1 to 15 bytes, much history |
| **ARM64** (AArch64) | Phones, Macs, servers | RISC, 4 bytes each |
| **RISC-V** | Embedded, research, growing | RISC, open, no licence fees |

**CISC** (complex instruction set) offers powerful instructions, such as adding to memory directly. **RISC** (reduced instruction set) has simple ones of equal size, and only loads and stores touch memory. In the 1980s this was a heated argument. Today x86 chips split their complex instructions into simple **micro-operations** inside, and the line is blurry. The fixed size of RISC instructions still makes decoding many at once easier.

## Performance in one formula

\\[ \text{time} = \text{instructions} \times \frac{\text{cycles}}{\text{instruction}} \times \frac{\text{seconds}}{\text{cycle}} \\]

A compiler reduces the first factor, the microarchitecture the second (**CPI**, or its inverse **IPC**), and physics limits the third. Clock speed alone therefore says little. A chip with 4 GHz that completes 5 instructions per cycle beats one with 6 GHz that completes 2.

## Jargon you can now read

| Term | Meaning |
|---|---|
| PC, instruction pointer | The address of the next instruction |
| Opcode, operand | Which operation; what it works on |
| Immediate | A constant inside the instruction |
| ISA / microarchitecture | The contract / one way to fulfil it |
| RISC, CISC | Simple regular instructions, or powerful irregular ones |
| IPC | Instructions completed per cycle |
| MMIO | Devices that appear as memory addresses |
| Interrupt | A signal that makes the CPU drop everything and run a handler |
| Emulator | Software that imitates a machine |

## Exercises

1. Why did the program take 25 cycles? Count them.
2. Write a program for our machine that multiplies 6 by 7.
3. Our `imm` has 16 bits. How could you load a 32-bit number?
4. Add `push` and `pop`, with r6 as the stack pointer. Then make nested calls work.

<details><summary>Answers</summary>

1. 3 to set up, 4 in each of 5 rounds, then `out` and `halt`: 3 + 20 + 2 = 25.
2. r0 = 0, r1 = 7, r2 = 1, r3 = 6. Loop: r0 += r3, r1 −= r2, jnz r1.
3. Store it in memory and `load` it, or add an instruction that sets the upper half. Real RISC machines do either.
4. push a: `r6 -= 1; memory[r6] = a`. pop a: `a = memory[r6]; r6 += 1`. A function that calls others starts with `push r7` and ends with `pop r7; ret`.

</details>

## Going deeper

- *The Elements of Computing Systems*, which builds a machine like this down to the gates and up to a game.
- *Computer Organization and Design* (RISC-V edition), Patterson and Hennessy.
- The RISC-V specification. The base integer set is short enough to read.
