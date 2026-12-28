# Embedded systems

For every computer you see, there are dozens that you don't: washing machine, brakes, pacemaker, light bulb. They often have 32 KB of memory, no operating system, cost 50 cents, and must run for ten years. Here everything from the machine part is directly in your hands.

## A microcontroller

Processor, memory (RAM 2 KB–1 MB), flash for the program, and **peripherals** on *one* chip: pins, timers, converters, serial interfaces. Usual: ARM Cortex-M (STM32, RP2040/2350), ESP32 (with Wi-Fi), RISC-V.

Your program is the only thing running. No `malloc` unless you bring one, no files, no processes. `main` never returns: where to?

## Registers: hardware as memory

Peripherals sit at addresses (**memory-mapped I/O**). Writing a bit switches a pin:

```c,no_run
#include <stdint.h>
#define GPIOA_MODER (*(volatile uint32_t *)0x40020000)   /* from the data sheet */
#define GPIOA_ODR   (*(volatile uint32_t *)0x40020014)

int main(void) {
    GPIOA_MODER = (GPIOA_MODER & ~(3u << 10)) | (1u << 10);      /* pin 5: output */
    for (;;) {
        GPIOA_ODR ^= 1u << 5;                                    /* toggle the LED */
        for (volatile int i = 0; i < 400000; i++) { }            /* crude waiting */
    }
}
```

`volatile` says: this access has an effect, never optimise it away or merge it. (It does *not* make anything thread-safe.)

The **data sheet** is your documentation, often 1000 pages. Nobody reads it from the beginning: search for the peripheral, find the register table.

## Polling, interrupts, DMA

- **Polling**: keep asking. Simple, wastes electricity.
- **Interrupt**: the hardware taps you on the shoulder. The routine (**ISR**) must be *short*: save the value, set a flag, get out. Work is done in the main loop.
- **DMA**: a helper copies data to memory while the CPU sleeps.

Between ISR and main program, there are the same races as between threads. The classic solution, without a lock: a ring buffer with *one* writer and *one* reader.

```c
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

#define SIZE 8                                       /* a power of two */
static uint8_t buffer[SIZE];
static _Atomic uint32_t head, tail;                  /* head: only the ISR writes. tail: only main. */
static uint32_t lost;

static void uart_isr(uint8_t byte) {                 /* called by the hardware */
    uint32_t h = atomic_load_explicit(&head, memory_order_relaxed);
    if (h - atomic_load_explicit(&tail, memory_order_acquire) == SIZE) { lost++; return; }
    buffer[h % SIZE] = byte;
    atomic_store_explicit(&head, h + 1, memory_order_release);   /* only now visible */
}
static bool read_byte(uint8_t *out) {
    uint32_t t = atomic_load_explicit(&tail, memory_order_relaxed);
    if (t == atomic_load_explicit(&head, memory_order_acquire)) return false;
    *out = buffer[t % SIZE];
    atomic_store_explicit(&tail, t + 1, memory_order_release);
    return true;
}

/* Debouncing: a real button bounces for a few milliseconds. */
static bool debounce(bool raw) {
    static uint8_t history; static bool pressed;
    history = (uint8_t)(history << 1 | raw);
    if (history == 0xFF) pressed = true;
    if (history == 0x00) pressed = false;
    return pressed;
}

int main(void) {
    for (const char *p = "hello, world"; *p; p++) uart_isr((uint8_t)*p);
    uint8_t c;
    while (read_byte(&c)) putchar(c);
    printf(" (%u lost, buffer too small)\n", lost);

    const char *signal = "0010110111111111111011111000100000000000";
    int raw = 0, clean = 0; bool r = false, d = false;
    for (const char *p = signal; *p; p++) {
        bool now = *p == '1', stable = debounce(now);
        raw += now && !r; clean += stable && !d;
        r = now; d = stable;
    }
    printf("presses: naive %d, debounced %d\n", raw, clean);
}
```

```output
hello, w (4 lost, buffer too small)
presses: naive 5, debounced 1
```

## Real time

**Real time ≠ fast.** It means: *on time, always*. The airbag needs to fire within 20 ms, in the worst case, not on average.

- **Hard**: being late is a catastrophe. **Soft**: being late is only annoying.
- So people work out the worst-case time (**WCET**), and avoid `malloc` and loops without a limit.
- **RTOS** (FreeRTOS, Zephyr): tasks with fixed priorities, the most important ready one *always* runs.
- **Priority inversion**: an unimportant task holds a lock that an important one needs, and a middling one pushes ahead. In 1997, this kept restarting *Mars Pathfinder*, on Mars. Repaired by radio, by switching on *priority inheritance*.
- **Rate-monotonic**: the shorter the period, the higher the priority.

## Talking to other chips

| | Wires | Speed | For |
|---|---|---|---|
| **UART** | 2 | slow | debugging, modules |
| **I²C** | 2, many devices with addresses | 100–400 kHz | sensors |
| **SPI** | 4, one *select* per device | tens of MHz | displays, flash |
| **CAN** | 2, noise-resistant, with priorities | 1 Mbit/s | cars |

If something doesn't work: a **logic analyser** for 10 euros shows what is really on the wire. Usual causes: common ground missing, 5 V to 3.3 V, pull-up resistor missing, wires swapped.

**PWM** switches a pin on and off very quickly. If it is on for 30% of the time, a lamp has 30% of its brightness, or a motor turns more slowly. An **ADC** measures voltages.

## Electricity

A button cell has 220 mAh. With 10 mA, that lasts a day, with 10 µA for two and a half years. So the device must *sleep*. Wake up, measure, send, go back to sleep: 99.9% of the time asleep.

## Control

Keep the temperature at 21°. The **PID controller**: reacts to the error (P), the accumulated error (I) and its change (D). See the numerics chapter and the robotics chapter.

## Robustness

- **Watchdog**: a timer that restarts everything unless it's regularly stroked.
- **Updates over the air**: two storage places (A/B), check the signature, start, and go back by itself if the new one doesn't report. Otherwise you have 10,000 bricks.
- **Security**: no standard passwords, no open debug ports. The Mirai botnet (2016) consisted of cameras.
- **MISRA C**, **ISO 26262**, **DO-178C**: rules for cars and aeroplanes.

**Rust** is a very good fit here: `no_std`, `embassy` (async without an operating system), and pins as types: wrong use doesn't compile.

## FPGAs

Not software on a chip, but *the circuit itself* configurable. You describe hardware (Verilog, VHDL), and everything runs *at the same time*. For very low latency, signal processing, chip prototypes. With the logic gates chapter, you have the beginning.

## Getting started

A Raspberry Pi Pico or an ESP32 for under 10 euros, breadboard, LED, button, temperature sensor. No other part of this book is so much fun for so little money.

## Jargon you can now read

| Term | Meaning |
|---|---|
| MCU, SoC | Microcontroller; whole system on one chip |
| Bare metal | Without an operating system |
| Peripheral, GPIO | Additional hardware; general pin |
| ISR, DMA | Interrupt routine; copying helper |
| HAL, BSP | Layer over the hardware; adaptation to a board |
| Firmware, flashing | Program in the device; loading it |
| JTAG, SWD | Debugging interfaces |
| RTOS, WCET | Real-time system; longest duration |
| Brick | Broken by a bad update |

## Exercises

1. Why is it enough for `head` and `tail` simply to keep counting, even past \\( 2^{32} \\)?
2. Blink an LED on a real board: first with waiting, then with a timer interrupt.
3. A sensor needs 5 mA for 10 ms once a minute, and otherwise 5 µA. How long does a 220 mAh cell last?

<details><summary>Answers</summary>

1. The subtraction works modulo \\( 2^{32} \\), and `SIZE` divides \\( 2^{32} \\).
3. Average: 5 mA × 10/60,000 ≈ 0.8 µA + 5 µA = 5.8 µA, i.e. about 4.3 years (in theory).

</details>

## Going deeper

- *The Embedded Rust Book*; *Making Embedded Systems*, Elecia White.
- "What Really Happened on Mars?", Glenn Reeves.
- nandland.com for FPGAs. Ben Eater's videos: a computer on breadboards.
