# Floating point

`0.1 + 0.2 == 0.3` is false in nearly every language. This is not a bug. It follows from squeezing an infinite set of numbers into 64 bits, and once you see how, floating point becomes predictable.

## Scientific notation in binary

There are infinitely many real numbers between 0 and 1, but only \\( 2^{64} \\) patterns. So we must choose which numbers can be stored. **Floating point** chooses them like scientific notation: 6.02 × 10²³ keeps a few digits and says where the point goes. In binary, it looks like this:

\\[ (-1)^{s} \times 1.f \times 2^{e} \\]

```text
double (64 bits):
 s  eeeeeeeeeee  ffffffffffffffffffffffffffffffffffffffffffffffffffff
 1      11                              52 bits
sign  exponent                    fraction (mantissa)
```

- The **sign** is one bit.
- The **exponent** is stored with an offset (**bias**) of 1023, so that it can be negative.
- The **fraction** holds the digits after the point. The digit before the point is always 1 in binary, so it is not stored. You get 53 bits of **precision** for the price of 52.

| Type | Bits | Decimal digits | Largest |
|---|---|---|---|
| `float` (f32, single) | 32 | about 7 | 3 × 10³⁸ |
| `double` (f64) | 64 | about 16 | 2 × 10³⁰⁸ |
| half (f16) | 16 | about 3 | 65504 |
| bfloat16 | 16 | about 2 | 3 × 10³⁸ |

The last two are for machine learning, where many rough numbers are better than few exact ones. Models are often stored with even fewer bits, which is called **quantisation** ([explained much later](../llm/quantisation-by-hand.md)).

## The numbers are not evenly spaced

Between 1 and 2 there are \\( 2^{52} \\) doubles. Between 2 and 4 there are just as many, twice as far apart. The gap to the next number is called an **ulp** (unit in the last place). It grows with the number:

- near 1, a `float` has steps of 0.0000001;
- near 16 million, the step is 1;
- beyond that, whole numbers are skipped.

The *relative* error stays about constant. It is at most \\( 2^{-53} \approx 1.1 \times 10^{-16} \\) for doubles. **Machine epsilon**, the gap between 1 and the next double, is twice that.

```c
#include <float.h>
#include <math.h>
#include <stdio.h>

int main(void) {
    printf("%.20f\n", 0.1);
    printf("%.17g\n", 0.1 + 0.2);
    float f = 16777216.0f;
    printf("%d\n", f + 1.0f == f);
    printf("epsilon %g\n", DBL_EPSILON);
    printf("next after 1000: +%g\n", nextafter(1000, 2000) - 1000);
}
```

```output
0.10000000000000000555
0.30000000000000004
1
epsilon 2.22045e-16
next after 1000: +1.13687e-13
```

0.1 in binary is 0.000110011001100…, repeating forever, as 1/3 does in decimal. It is cut off, and the tiny errors show up when you add.

This is also why games in big worlds jitter. Far from the origin, positions in `float` can only take coarse steps. 100 km out, the step is 8 mm. Engines move the origin along with the player.

## Rules for survival

**Each operation is rounded correctly.** IEEE 754, the standard that all CPUs follow, demands that +, −, ×, ÷ and √ return the exact result, rounded to the nearest number that can be stored. So floating point is not vague. It is exact about being inexact.

**Addition is not associative.** \\( (a + b) + c \\) can differ from \\( a + (b + c) \\). For that reason compilers will not reorder your sums unless you allow it (`-ffast-math`), and a parallel sum may give different digits from run to run.

**Subtracting nearly equal numbers destroys precision.** If two numbers agree in 14 of 16 digits, their difference has only 2 good digits. This is **catastrophic cancellation**. Rewrite the formula where you can: \\( \sqrt{x+1} - \sqrt{x} \\) is better as \\( 1/(\sqrt{x+1} + \sqrt{x}) \\).

**Adding small to large loses the small.** Adding 1 to 10¹⁶ changes nothing. To sum many numbers, add small ones first, or carry the lost part along:

```c
#include <stdio.h>

int main(void) {
    float naive = 0, sum = 0, lost = 0;
    for (int i = 0; i < 10000000; i++) {
        naive += 0.1f;
        float y = 0.1f - lost;         /* Kahan summation */
        float t = sum + y;
        lost = (t - sum) - y;
        sum = t;
    }
    printf("naive %.1f, kahan %.1f\n", naive, sum);
}
```

```output
naive 1087937.0, kahan 1000000.0
```

The naive result is off by almost 9%. (With `-ffast-math`, the compiler would "simplify" the correction to zero.)

**Comparing.** Do not use `==` after a computation. Ask whether two numbers are close, and choose the tolerance to suit your problem:

```text
fabs(a - b) <= absolute_tolerance + relative_tolerance * max(fabs(a), fabs(b))
```

`== 0.0` before a division is fine, and so is comparing values that were only copied, never computed.

**Money.** Do not use floats. Store whole cents (or smaller units) in integers, or use a decimal type.

## Special values

- **Infinity**: the result of 1.0 / 0.0, or of overflow.
- **NaN**, "not a number": the result of 0.0 / 0.0 or √−1. NaN spreads through all later computations. It is not equal to anything, *itself included*. `x != x` is the classic test for it. One NaN in an array can break a sort, and one NaN in a neural network ruins the training run.
- **Negative zero**: equals zero, but 1 / −0.0 is −∞.
- **Subnormals** (or denormals): numbers extremely close to zero that give up precision to avoid a sudden gap. On some CPUs they are up to a hundred times slower. Audio software switches them off.

## Fixed point

The alternative: store an integer and agree that the point is at a fixed place. "Cents" are fixed point. The spacing is even and arithmetic is exact, but the range is small. It is used for money, on small microcontrollers, in fonts, and in games that need exactly the same result on every machine.

## A famous hack

The game Quake III needed \\( 1/\sqrt{x} \\) millions of times a second for its lighting. Its code read the bits of a float *as an integer*, shifted them right by one, subtracted them from a magic number, and read them as a float again. That works because the exponent sits in the top bits, so the integer is roughly the logarithm of the number. Halving and negating a logarithm gives the inverse square root. One step of Newton's method then polishes the result.

```c
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

float fast_inverse_sqrt(float x) {
    uint32_t i;
    float y;
    memcpy(&i, &x, 4);                    /* the bits, unchanged */
    i = 0x5f3759df - (i >> 1);
    memcpy(&y, &i, 4);
    return y * (1.5f - 0.5f * x * y * y); /* one step of Newton */
}

int main(void) {
    printf("%.5f instead of %.5f\n", fast_inverse_sqrt(10), 1 / sqrtf(10));
}
```

```output
0.31569 instead of 0.31623
```

Today CPUs have an instruction for this, so do not copy it. But you can now read any discussion about it.

## Jargon you can now read

| Term | Meaning |
|---|---|
| IEEE 754 | The standard for floating point |
| Mantissa, significand | The digits |
| ulp | The gap between neighbouring numbers |
| Epsilon | The gap after 1.0, or loosely any small tolerance |
| Catastrophic cancellation | Losing digits by subtracting similar numbers |
| NaN | Not a number, unequal even to itself |
| Denormal, subnormal | Tiny numbers with reduced precision |
| Quantisation | Storing with fewer bits, on purpose |
| Bit-exact, deterministic | The same bits on every run or machine |

## Exercises

1. Which of these are stored exactly in a double: 0.5, 0.2, 0.75, 1/3, 1000000?
2. `for (float t = 0; t != 1; t += 0.1f)`: what happens?
3. JavaScript has only doubles. A server sends the ID 9007199254740993. What does the browser see?
4. In the variance formula \\( E[X^2] - E[X]^2 \\), what goes wrong for large values with a small spread?

<details><summary>Answers</summary>

1. 0.5, 0.75 and 1000000: sums of powers of two within the range.
2. t probably never equals 1 exactly, so the loop does not end. Count with an integer and compute t from it.
3. 9007199254740992, since \\( 2^{53} + 1 \\) cannot be stored. This is why APIs send large IDs as strings.
4. Catastrophic cancellation: two huge, nearly equal numbers. The result can even be negative. Welford's algorithm avoids it.

</details>

## Going deeper

- "What Every Computer Scientist Should Know About Floating-Point Arithmetic", David Goldberg.
- Bruce Dawson's blog *Random ASCII*, the series on floating point.
- float.exposed, a website that shows the bits of any number.
