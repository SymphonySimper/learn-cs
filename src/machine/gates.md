# From transistors to logic gates

How can a piece of sand compute? The answer takes only one component: a switch that is operated by electricity in place of a finger.

## Electricity in three sentences

**Voltage** is pressure, **current** is flow, and **resistance** is how narrow the pipe is. Current flows from high to low voltage if there is a path. A point connected to the supply reads as 1, and one connected to ground reads as 0.

## The transistor

A light switch is moved by a hand. A **transistor** is a switch moved by a voltage. The common type, the **MOSFET**, has a **gate** (the control) between a **source** and a **drain**:

```text
      gate                    n-type: conducts when the gate is 1
       |                      p-type: conducts when the gate is 0
 source ---- drain
```

Since the output of one switch can control the next, switches can be chained. This is the whole trick. Relays (switches moved by magnets) and vacuum tubes did the same job before. Transistors won because they can be made tiny: a modern chip has tens of billions of them.

They are made of silicon, a **semiconductor**. Pure silicon hardly conducts. Adding traces of other elements (**doping**) gives it extra electrons (n-type) or missing ones (p-type). The gate's voltage pulls charges into the channel or pushes them out, which opens and closes the path.

## Gates

An inverter, or NOT gate, needs one transistor of each type:

```text
      supply (1)
         |
   +--o| p            in = 0: p conducts, out is joined to the supply = 1
in-+     +---- out    in = 1: n conducts, out is joined to ground     = 0
   +---| n
         |
      ground (0)
```

At any moment only one of the two conducts, so in a steady state almost no current flows from supply to ground. This pairing is called **CMOS** (complementary metal-oxide semiconductor). Power is used mainly when something *changes*, because each change charges or drains tiny capacitors.

With four transistors you get **NAND** ("not and"):

| A | B | A NAND B |
|---|---|---|
| 0 | 0 | 1 |
| 0 | 1 | 1 |
| 1 | 0 | 1 |
| 1 | 1 | 0 |

NAND is **universal**: every other gate can be built from it alone.

```c
#include <stdio.h>

int nand(int a, int b) { return !(a && b); }

int not_(int a)        { return nand(a, a); }
int and_(int a, int b) { return not_(nand(a, b)); }
int or_(int a, int b)  { return nand(not_(a), not_(b)); }   /* De Morgan */
int xor_(int a, int b) {
    int n = nand(a, b);
    return nand(nand(a, n), nand(b, n));
}
/* A multiplexer: if (s) b else a, without an if. */
int mux(int s, int a, int b) { return nand(nand(a, not_(s)), nand(b, s)); }

int main(void) {
    printf("a b | and or xor\n");
    for (int a = 0; a < 2; a++)
        for (int b = 0; b < 2; b++)
            printf("%d %d |  %d  %d  %d\n", a, b, and_(a, b), or_(a, b), xor_(a, b));
    printf("mux: %d %d\n", mux(0, 1, 0), mux(1, 1, 0));
}
```

```output
a b | and or xor
0 0 |  0  0  0
0 1 |  0  1  1
1 0 |  0  1  1
1 1 |  1  1  0
mux: 1 0
```

## Any table can be built

Suppose that you want any function of some bits, given as a table. For each row where the output is 1, make an AND of the inputs (with NOT where the row has a 0). Then OR them all together. So **every** Boolean function can be made from AND, OR and NOT, which means from NAND.

The result may be larger than needed. The rules of **Boolean algebra** (distributive, De Morgan and the rest) shrink it. Tools do this now.

Another way is simply to store the table: use the inputs as an address, and read out the answer. This is a **lookup table** (LUT). An **FPGA** is a chip with a huge number of small LUTs and configurable wires between them. You load a file, and it becomes any circuit you like.

## Delay

A gate needs time, some picoseconds, to switch. A chain of gates is as slow as the sum of its parts. The longest chain in a circuit, the **critical path**, decides how fast it can be clocked. In 0.25 ns, one cycle at 4 GHz, light travels 7.5 cm, and signals on a chip go much more slowly. The physical size of a chip is a real limit.

## How chips are made, and why they stopped getting faster

A pattern is projected with light onto a disc of silicon (a **wafer**), and the exposed parts are etched away or filled. This **photolithography** is repeated for dozens of layers. The finest layers use extreme ultraviolet light (**EUV**).

**Moore's law** observed that the number of transistors on a chip doubles about every two years. For a long time there was a second gift, **Dennard scaling**: smaller transistors also needed less voltage, so the power per area stayed the same, and clocks could go up for free.

Around 2005, the second gift ended. Voltage could not fall further without transistors leaking when "off". Power, and so heat, became the limit. The result is **the free lunch being over**:

- clock speeds have stayed around 3 to 6 GHz since then;
- extra transistors went into more cores, larger caches and special-purpose units;
- not all of a chip can run at full power at once (**dark silicon**).

This is why you, as a programmer, have to care about parallelism.

Names such as "3 nm" once measured a part of the transistor. Today they are marketing labels for generations.

## Jargon you can now read

| Term | Meaning |
|---|---|
| CMOS | Pairs of opposite transistors, the standard technology |
| Gate | A small circuit for a logic function. Also the control terminal of a transistor |
| Truth table | Outputs for all inputs |
| Mux, multiplexer | A circuit that selects one of several inputs |
| Critical path | The slowest chain. Also used for projects and requests |
| Dynamic / static power | Used by switching / by leaking |
| TDP | Thermal design power: the heat that the cooling has to handle |
| Process node | A generation of chip making, like "5 nm" |
| FPGA, ASIC | A chip that can be rewired, a chip made for one purpose |
| Fab, tape-out, yield | A chip factory, sending off the final design, the share of good chips |

## Exercises

1. Build XNOR (1 when both are equal) from the functions above.
2. A vote: three inputs, and the output is 1 if at least two are 1. Write it with AND and OR.
3. Power from switching is proportional to C · V² · f. By how much does it drop if voltage and frequency are both cut by 20%? What does that say about two slower cores versus one fast core?

<details><summary>Answers</summary>

1. `not_(xor_(a, b))`.
2. (A and B) or (A and C) or (B and C). You will meet this in the next chapter as the carry of an adder.
3. 0.8³ ≈ 0.51, so about half. Two cores at 80% speed use the power of one fast core and do up to 1.6 times the work, if the work can be split.

</details>

## Going deeper

- *Code: The Hidden Language of Computer Hardware and Software*, Charles Petzold. The best popular book on this, and a pleasure.
- Nandgame (nandgame.com), where you build a computer from NAND gates in the browser.
- *The Elements of Computing Systems* (Nand2Tetris), Nisan and Schocken.
