# Bits, bytes and integers

A computer stores only one kind of thing: a pattern of switches that are on or off. Numbers, text, pictures and programs are *agreements* about what the patterns mean. Nothing in memory says "I am a number". This chapter covers the agreements for whole numbers.

## Why two values

A wire carries a voltage. You could divide the range into ten levels and work in decimal, but then a little noise turns a 4 into a 5. With two levels far apart, noise has to be enormous to do harm. Two values are robust, and that is the whole reason.

A **bit** is one such choice, 0 or 1. Eight bits are a **byte**, with \\( 2^8 = 256 \\) patterns. A **word** is the size a CPU handles most naturally, today 64 bits. (In x86 documentation "word" means 16 bits, for historical reasons.)

## Binary and hexadecimal

Decimal 325 means 3 · 100 + 2 · 10 + 5 · 1. Binary works the same way with powers of two:

```text
 1    0    1    1    0
16    8    4    2    1      16 + 4 + 2 = 22
```

To convert to binary, divide by 2 repeatedly and read the remainders backwards.

Binary is long, so people write **hexadecimal**, base 16, with digits 0–9 and a–f. One hex digit is exactly four bits, so you can convert by eye:

```text
1101 1110 1010 1101
   d    e    a    d     = 0xdead
```

A byte is two hex digits, `00` to `ff`. The prefix `0x` marks hex, and `0b` marks binary.

## Negative numbers: two's complement

With 8 bits you have a clock with 256 positions. Counting up from 255 brings you to 0. So let 255 mean −1, 254 mean −2, and so on: the upper half of the clock becomes the negative numbers.

| Bits | Unsigned | Signed |
|---|---|---|
| `0000 0000` | 0 | 0 |
| `0111 1111` | 127 | 127 |
| `1000 0000` | 128 | −128 |
| `1111 1111` | 255 | −1 |

This is **two's complement**. Its beauty is that the adder does not need to know whether numbers are signed. 5 + 255 = 260, which wraps to 4. And 5 + (−1) = 4. The same bits, the same circuit.

- The top bit tells the sign.
- To negate: flip all bits and add 1.
- The range is lopsided: −128 to 127. So −(−128) does not fit, and `abs` of the smallest number is still negative.

## Sizes and overflow

| Type in C | Type in Rust | Range |
|---|---|---|
| `uint8_t` | `u8` | 0 to 255 |
| `int16_t` | `i16` | ±32 thousand |
| `int32_t` | `i32` | ±2.1 billion |
| `uint32_t` | `u32` | 0 to 4.3 billion |
| `int64_t` | `i64` | ±9.2 × 10¹⁸ |

When a result does not fit, it **overflows**. What happens then depends on the language:

- C: unsigned wraps. **Signed overflow is undefined behaviour**, and the compiler may assume that it never happens. A later chapter shows how badly that can end.
- Rust: panics in debug builds and wraps in release builds. You can ask for `wrapping_add`, `checked_add` or `saturating_add`.
- Python: integers grow as needed.
- JavaScript: numbers are floating point and exact only up to \\( 2^{53} \\).

Famous cases: the first Ariane 5 rocket was lost in 1996 after a value did not fit into 16 bits. YouTube's view counter had to be moved to 64 bits in 2014. And Unix time in a signed 32-bit integer ends on 19 January 2038.

**Converting** between sizes: going up, unsigned values are filled with zeros (**zero extension**), and signed ones with copies of the sign bit (**sign extension**). Going down cuts off the top bits without asking.

C has a trap when you mix signed and unsigned: the signed value is converted.

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    unsigned one = 1;
    int minus = -1;
    printf("-1 < 1u is %d\n", (unsigned)minus < one);   /* what `minus < one` does */
    uint8_t small = (uint8_t)300;                       /* 300 - 256 */
    int8_t s = (int8_t)200;                             /* 200 - 256 */
    printf("%u %d\n", small, s);
    printf("%u\n", one - 2);
    printf("%zu bytes in a long\n", sizeof(long));
}
```

```output
-1 < 1u is 0
44 -56
4294967295
8 bytes in a long
```

## Bit operations

| Operator | Name | Used to |
|---|---|---|
| `a & b` | AND | keep selected bits (a **mask**), test a bit |
| `a \| b` | OR | set bits |
| `a ^ b` | XOR | flip bits, find differences |
| `~a` | NOT | invert all |
| `a << n` | left shift | multiply by \\( 2^n \\) |
| `a >> n` | right shift | divide by \\( 2^n \\), rounding down |

Four patterns cover most uses. For bit number n:

```text
set      x |=  (1u << n)
clear    x &= ~(1u << n)
toggle   x ^=  (1u << n)
test     (x >> n) & 1
```

Flags are packed like this: `open(path, O_CREAT | O_WRONLY)` passes two yes/no answers in one integer. Unix permissions `rwxr-xr-x` are nine bits, written in base 8 as 755.

Two classics that you will meet in real code:

```c
#include <stdint.h>
#include <stdio.h>

int is_power_of_two(uint32_t x) { return x && !(x & (x - 1)); }

int count_ones(uint32_t x) {
    int n = 0;
    while (x) { x &= x - 1; n++; }      /* removes the lowest set bit */
    return n;
}

/* Rounds up to a multiple of align, which must be a power of two. */
uint32_t align_up(uint32_t x, uint32_t align) {
    return (x + align - 1) & ~(align - 1);
}

int main(void) {
    printf("%d %d\n", is_power_of_two(64), is_power_of_two(96));
    printf("%d\n", count_ones(0xff01));
    printf("%u %u\n", align_up(13, 8), align_up(16, 8));
    uint32_t colour = 0x3366cc;
    printf("r=%u g=%u b=%u\n", colour >> 16 & 0xff, colour >> 8 & 0xff, colour & 0xff);
}
```

```output
1 0
9
16 16
r=51 g=102 b=204
```

Why does `x & (x - 1)` work? Subtracting 1 turns the lowest set bit into 0 and all zeros below it into ones. Everything above stays. The AND then wipes out that lowest part.

## Byte order

The number `0x12345678` needs four bytes in memory. Which one comes first?

```text
address:         0   1   2   3
little-endian:  78  56  34  12      x86, ARM as normally used, RISC-V
big-endian:     12  34  56  78      network protocols, some file formats
```

**Little-endian** puts the least significant byte first. It matters only when bytes leave the machine or when you look at the same memory with two types. Network protocols use big-endian (**network byte order**), so programs convert with `htonl` ("host to network long"). If a value looks like 16777216 where you expected 1, someone forgot: that is 1 with its bytes reversed.

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint32_t x = 0x12345678;
    unsigned char *p = (unsigned char *)&x;
    printf("%02x %02x %02x %02x\n", p[0], p[1], p[2], p[3]);
    printf("%u\n", __builtin_bswap32(1));
}
```

```output
78 56 34 12
16777216
```

To store numbers in files or on the network, do not dump memory. Write bytes in an order you chose, using shifts. Then it works on every machine.

## Jargon you can now read

| Term | Meaning |
|---|---|
| MSB, LSB | Most and least significant bit (or byte) |
| Nibble | Four bits, one hex digit |
| Two's complement | The usual way to store negative integers |
| Mask | A pattern used with AND to select bits |
| Popcount | The number of set bits |
| Endianness | The order of bytes in a multi-byte number |
| Saturating arithmetic | Stops at the maximum instead of wrapping |
| Sign extension | Filling new top bits with the sign |
| Magic number | A fixed pattern at the start of a file that tells its type |

## Exercises

1. Write 200 in binary and hex. What is that byte as a signed number?
2. Why is `(lo + hi) / 2` a bug in binary search? How do you fix it?
3. Swap two integers with XOR and no third variable. Why should you not do so in real code?
4. A file starts with the bytes `89 50 4e 47`. Find out what it is.
5. How many bits must change to go from `0b1011` to `0b0010`? Which operations tell you?

<details><summary>Answers</summary>

1. `1100 1000`, `0xc8`. Signed: 200 − 256 = −56.
2. The sum can overflow. Write `lo + (hi - lo) / 2`. This bug was in Java's standard library for nine years.
3. `a ^= b; b ^= a; a ^= b;`. It is no faster, it is harder to read, and it zeroes the value if both names refer to the same variable.
4. PNG. `50 4e 47` is "PNG" in ASCII.
5. XOR gives `1001`, and its popcount is 2. That is the Hamming distance.

</details>

## Going deeper

- *Hacker's Delight*, Henry Warren. The whole art of bit tricks.
- "Bit Twiddling Hacks", Sean Eron Anderson (website).
- *Computer Systems: A Programmer's Perspective*, chapter 2.
