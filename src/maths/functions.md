# Functions, exponents and logarithms

A **function** is a rule that takes an input and gives exactly one output. In maths, functions are pure: the same input always gives the same output, and nothing else happens. Programmers borrowed the word and then let it lie. When someone says "a pure function", they mean "one like in maths".

We write \\( f: A \to B \\) for a function from set A (the **domain**) to set B (the **codomain**). This is a type signature. `double sqrt(double)` says the same thing, and leaves out that negative inputs are not really in the domain.

**Composition** feeds one function into another: \\( (g \circ f)(x) = g(f(x)) \\). A Unix pipe is composition. The **inverse** \\( f^{-1} \\) undoes \\( f \\), and exists only if no two inputs share an output. A hash function has no inverse, because many inputs share each output. An encryption function must have one, or nobody could decrypt.

## Shapes of growth

What matters most about a function in computing is how fast it grows.

| Name | Formula | n = 10 | n = 100 | n = 1000 |
|---|---|---|---|---|
| Constant | 1 | 1 | 1 | 1 |
| Logarithmic | log₂ n | 3.3 | 6.6 | 10 |
| Linear | n | 10 | 100 | 1000 |
| Quadratic | n² | 100 | 10,000 | 1,000,000 |
| Exponential | 2ⁿ | 1024 | 1.3 × 10³⁰ | more than there are atoms |

In a **linear** function \\( y = mx + b \\), each step in x adds the same amount, \\( m \\), the **slope**. In an **exponential** function, each step *multiplies* by the same amount.

## Exponents

\\( 2^5 \\) means five twos multiplied together. All the rules follow from counting them:

| Rule | Why |
|---|---|
| \\( b^x \cdot b^y = b^{x+y} \\) | x of them, then y more |
| \\( b^x / b^y = b^{x-y} \\) | cancel y of them |
| \\( (b^x)^y = b^{xy} \\) | y groups of x |
| \\( b^0 = 1 \\) | from \\( b^x / b^x \\) |
| \\( b^{-x} = 1 / b^x \\) | keep subtracting past 0 |
| \\( b^{1/2} = \sqrt{b} \\) | the thing that, squared, gives b |

Powers of two are the native units of computing, so learn these: \\( 2^{8} = 256 \\), \\( 2^{10} = 1024 \\), \\( 2^{16} = 65{,}536 \\), \\( 2^{32} \approx 4.3 \\) billion, \\( 2^{64} \approx 1.8 \times 10^{19} \\).

Here is a shortcut: \\( 2^{10} \approx 10^3 \\). So \\( 2^{40} \\) is about \\( 10^{12} \\), a trillion, because it is \\( 2^{10} \\) four times over.

> **Units.** A kilobyte (KB) is officially 1000 bytes, and a kibibyte (KiB) is 1024. Much software says KB and means 1024. Disk makers use 1000, and operating systems often show 1024. That is why a "1 TB" disk looks like 931 GB.

## Logarithms

A logarithm answers: **how many times must I multiply the base to get this number?**

\\[ \log_2 8 = 3 \quad \text{because} \quad 2^3 = 8 \\]

It is the inverse of the exponential. Three ways to think of \\( \log_2 n \\), all useful:

- How many times can you **halve** n before you reach 1?
- How **deep** is a balanced tree with n leaves, if each node has two children?
- Roughly how many **bits** does it take to write n?

That is why logarithms are everywhere. A binary search halves the range at each step, so finding one item among a billion takes about 30 steps. For a trillion items, it takes 40. The input grew a thousandfold, and the work grew by a third.

```c
#include <stdio.h>

int main(void) {
    long sizes[] = {1000, 1000000, 1000000000, 1000000000000};
    for (int i = 0; i < 4; i++) {
        int halvings = 0;
        for (long n = sizes[i]; n > 1; n /= 2) halvings++;
        printf("%14ld items: %d halvings\n", sizes[i], halvings);
    }
}
```

```output
          1000 items: 9 halvings
       1000000 items: 19 halvings
    1000000000 items: 29 halvings
 1000000000000 items: 39 halvings
```

The rules are the exponent rules read backwards:

\\[ \log(xy) = \log x + \log y \qquad \log(x^k) = k \log x \qquad \log_b x = \frac{\log_a x}{\log_a b} \\]

The first turns multiplication into addition. Programs use it when they must multiply thousands of tiny probabilities: the product would underflow to zero, so they add logarithms instead. You will meet **log-probabilities** in machine learning for exactly this reason.

The third says that changing the base only multiplies by a constant. So when we care about growth and not constants, we write \\( \log n \\) and do not name the base.

Common bases: 2 in computing, 10 for people (sound in decibels, earthquakes), and \\( e \\) in calculus.

## The number e

Put 1 unit of money in a bank at 100% yearly interest. Paid once, you end with 2. If it is paid as 50% twice, you end with \\( 1.5^2 = 2.25 \\). Paid n times:

\\[ \left(1 + \frac{1}{n}\right)^n \to e \approx 2.71828 \\]

So \\( e \\) is what continuous growth gives. The **natural logarithm**, \\( \ln x \\), has base \\( e \\). (In most programming languages, `log` means `ln`. Watch for that.) Calculus will show why \\( e \\) is the natural choice: \\( e^x \\) is its own rate of change.

It also answers a practical question. If something fails with a chance of 1 in n, and you try n times, the chance that it never fails is about \\( 1/e \\), or 37%. "A one-in-a-million bug" in a system with a million requests has a 63% chance to appear.

## Reading logarithmic graphs

On a normal axis, equal distances *add* the same amount. On a **logarithmic axis**, equal distances *multiply* by the same amount: 1, 10, 100, 1000.

- Exponential growth is a straight line if only the y axis is logarithmic.
- A power such as \\( n^2 \\) is a straight line if both axes are, and its slope is the power.

So you can find the complexity of a real program: time it at several sizes, plot both axes as logarithms, and read the slope. Slope 1 is linear, 2 is quadratic.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Pure function | Same input, same output, no side effects |
| Domain, codomain | The set of allowed inputs, the set outputs come from |
| Inverse | The function that undoes another |
| Exponential growth | Multiplying by a fixed factor each step (not just "fast") |
| Order of magnitude | A factor of ten |
| Log-log plot | Both axes logarithmic, so powers become straight lines |
| Monotonic | Only ever goes one way (never decreases, or never increases) |

## Exercises

1. Without a calculator, about how many bits do you need to give each of 8 billion people a different number?
2. A user table doubles every year and has 1 million rows. When does it pass 1 billion?
3. Your program takes 0.1 s for n = 1000, 0.4 s for 2000 and 1.6 s for 4000. How does it grow?
4. Simplify \\( \log_2(4^n) \\).

<details><summary>Answers</summary>

1. \\( 2^{33} = 2^3 \times 2^{30} \approx 8.6 \\) billion, so 33 bits. 32 is not enough, which is also why IPv4 addresses ran out.
2. A factor of 1000 is about \\( 2^{10} \\), so about 10 years.
3. Doubling n multiplies the time by 4, so it is quadratic.
4. \\( \log_2(2^{2n}) = 2n \\).

</details>

## Going deeper

- 3Blue1Brown, "Logarithm Fundamentals" and "What's so special about Euler's number e?" (videos).
- *Programming Pearls*, Jon Bentley, the column on back-of-the-envelope estimates.
