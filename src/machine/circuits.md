# Circuits that compute and remember

Gates give us logic. This chapter builds the two things a computer needs from them: circuits that do arithmetic, and circuits that remember.

## Adding

Adding two bits gives a sum and a carry:

| A | B | carry | sum |
|---|---|---|---|
| 0 | 0 | 0 | 0 |
| 0 | 1 | 0 | 1 |
| 1 | 0 | 0 | 1 |
| 1 | 1 | 1 | 0 |

The sum is XOR and the carry is AND. This is a **half adder**. To add longer numbers, each position must also take in the carry from its right. This is a **full adder**: sum = A xor B xor C, and the carry is the majority of the three.

Chain them, and you add numbers of any width:

```c
#include <stdint.h>
#include <stdio.h>

uint8_t add8(uint8_t a, uint8_t b, int carry, int *carry_out) {
    uint8_t sum = 0;
    for (int i = 0; i < 8; i++) {
        int x = a >> i & 1, y = b >> i & 1;
        sum |= (x ^ y ^ carry) << i;
        carry = (x & y) | (carry & (x ^ y));
    }
    *carry_out = carry;
    return sum;
}

int main(void) {
    int c;
    uint8_t r = add8(100, 55, 0, &c);
    printf("100 + 55 = %u, carry %d\n", r, c);
    r = add8(200, 100, 0, &c);
    printf("200 + 100 = %u, carry %d\n", r, c);
    /* a - b is a + ~b + 1: two's complement at work */
    r = add8(100, (uint8_t)~55, 1, &c);
    printf("100 - 55 = %u\n", r);
}
```

```output
100 + 55 = 155, carry 0
200 + 100 = 44, carry 1
100 - 55 = 45
```

Subtraction needs no circuit of its own: invert the second input and set the first carry.

This **ripple-carry adder** is slow, since the last bit must wait for all the carries before it. Real adders compute carries for groups ahead of time (**carry-lookahead**), so the delay grows with the logarithm of the width.

An **ALU** (arithmetic logic unit) does several operations on the same inputs at once (add, and, or, xor, compare), and a multiplexer picks the one you asked for. It also outputs **flags**: was the result zero, negative, did it carry or overflow? Conditional jumps look at these.

Multiplication adds shifted copies, as you learned on paper. Hardware adds them in a tree and takes about 3 to 4 cycles. Division cannot be split up that way and takes 10 to 40. This is why compilers replace a division by a constant with a multiplication and a shift.

## Remembering

So far, outputs depend only on present inputs. Such circuits are **combinational**. To remember, feed an output back to an input. Two NOR gates holding each other:

```text
 R ---[NOR]---+--- Q
     +--^     |
     |  +-----|--+
     +--------+  |
 S ---[NOR]---+--+
        ^ Q       (each gate's output is an input of the other)
```

Pulse S and Q becomes 1. Release it, and Q *stays* 1, because the gates confirm each other. Pulse R, and it becomes 0. This is a **latch**: one bit of memory, made of a loop.

A **flip-flop** refines it: it copies its input only at the instant when a **clock** signal rises, and holds it otherwise. Put 64 side by side and you have a **register**.

## The clock

Signals take different paths and arrive at different times, so for a moment the outputs of a circuit are wrong. The clock solves this for everybody:

```text
 [registers] --> [combinational logic] --> [registers]
      ^                                         ^
      +------------------ clock ----------------+
```

At each tick, the registers take in the results, and their new values start to run through the logic. The next tick must come only after everything has settled. So the **clock period must be longer than the critical path**. To run faster, make the logic between registers shorter. This is what the pipelines chapter is about.

If an input changes exactly at the tick, a flip-flop can hang between 0 and 1 for a while (**metastability**). Signals from outside are passed through two flip-flops in a row for this reason. Even at the lowest level, talking to something that does not share your clock is hard. The same theme returns with distributed systems.

## Memory arrays

Flip-flops are fast and large. When you need more storage, there are two other kinds:

| Type | One bit is | Speed | Used for |
|---|---|---|---|
| **SRAM** | a loop of 6 transistors | about 1 ns | caches |
| **DRAM** | 1 transistor + 1 tiny capacitor | about 80 ns altogether | main memory |
| **Flash** | charge trapped in a transistor | 50 µs | SSDs, keeps data without power |

A DRAM capacitor leaks, so every row must be read and written back about every 64 ms (**refresh**). Reading a row also empties it, so it is copied into a **row buffer** first. A second read from the same row is then faster. Already here, neighbouring data is cheaper than scattered data.

Reading the same rows over and over can flip bits in the rows next to them. This **Rowhammer** effect has been used to break security: physics leaking through the abstraction.

A **decoder** turns an n-bit address into one active line out of \\( 2^n \\), which selects the row. That is what an **address** is, physically: a pattern that opens one row of gates.

## State machines

Combine registers (the current **state**) with logic (what comes next), and you have a **finite state machine** ([explained slowly later](../theory/by-hand.md)):

```text
                +-------- coin -------+
                |                     v
             [locked]             [unlocked]
                ^                     |
                +-------- push -------+
```

A traffic light, a vending machine, the TCP protocol and a parser are all state machines. A CPU is one as well, a very big one. Whenever a program has flags such as `isLoading`, `hasError` and `isDone`, drawing the state machine will improve it.

## Hardware description languages

Nobody draws gates by hand any more. Circuits are written in **Verilog**, **SystemVerilog** or **VHDL**, and a tool turns the text into gates (**synthesis**):

```verilog
module counter(input clk, input reset, output reg [7:0] count);
  always @(posedge clk)
    if (reset) count <= 0;
    else       count <= count + 1;
endmodule
```

It looks like a program, but it describes things that all exist at once. `posedge clk` means "at each rising edge of the clock". Such code is called **RTL** (register transfer level).

## Jargon you can now read

| Term | Meaning |
|---|---|
| ALU | The arithmetic and logic part of a CPU |
| Combinational / sequential | Without / with memory |
| Flip-flop, latch | One-bit memories, with / without a clock edge |
| Register | A row of flip-flops that holds one value |
| SRAM, DRAM | Fast memory in caches, dense memory in RAM sticks |
| FSM | Finite state machine |
| Clock domain | The parts that share one clock |
| RTL, Verilog, VHDL | Describing hardware as text |
| Metastability | A bit stuck between 0 and 1 for a moment |

## Exercises

1. How does an adder show that two *signed* numbers overflowed?
2. How many full adders does a 64-bit ripple adder need? If each takes 20 ps for its carry, what is the highest clock rate?
3. Draw a state machine that recognises the button sequence up, up, down.
4. Why is an L1 cache only tens of kilobytes in size?

<details><summary>Answers</summary>

1. Both inputs have the same sign and the result has the other. In hardware: the carry into the top bit differs from the carry out of it.
2. 64. 1.28 ns, so about 780 MHz, before any other work.
3. States: start, U, UU, done. Up: start → U → UU, and UU stays at UU. Down: UU → done, anything else → start. Note that "up, up, up, down" must succeed.
4. SRAM is large per bit, and bigger arrays have longer wires and are therefore slower. Being small is what makes it fast.

</details>

## Going deeper

- *Digital Design and Computer Architecture*, Harris and Harris. From gates to a full processor, with Verilog.
- Ben Eater's videos, in which he builds a computer on breadboards.
