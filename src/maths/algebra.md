# Numbers, algebra and notation

Maths looks hard partly because of its notation. Notation is a compressed language, much like code: dense, precise, and unreadable until someone tells you what the symbols mean. This chapter gives you the reading skills. Nothing here is difficult, but later chapters will assume all of it.

## Kinds of numbers

Mathematicians sort numbers into sets, each containing the one before:

| Symbol | Name | Examples | Closest thing in code |
|---|---|---|---|
| ℕ | Natural numbers | 0, 1, 2, 3 | `unsigned` |
| ℤ | Integers | −2, −1, 0, 1 | `int` |
| ℚ | Rational numbers (fractions) | 1/2, −7/3 | a pair of integers |
| ℝ | Real numbers | √2, π, 0.1 | `double`, but only roughly |
| ℂ | Complex numbers | 3 + 2i | a pair of doubles |

(Some authors start ℕ at 1. Computer scientists nearly always start at 0.)

Each set exists because the previous one had a hole. Subtract 5 from 3 and you leave ℕ. Divide 1 by 2 and you leave ℤ. Take the square root of 2 and you leave ℚ. Take the square root of −1 and you leave ℝ.

Code has the same holes, and they are bugs. In C, `1 / 2` is 0, and `3u - 5u` is 4294967294. The types in your program are sets of numbers with limits, and a limit you forgot about is a classic source of failures.

## A variable is a name for a number

In code, `x = x + 1` is an instruction: change `x`. In maths, \\( x = x + 1 \\) is a claim, and a false one, because no number equals itself plus one. Maths variables do not change. An equation says that two things *are* the same.

That makes one move legal, and all of basic algebra comes from it: **if two things are equal, doing the same thing to both keeps them equal.**

Solve \\( 3x + 4 = 19 \\):

\\[ 3x + 4 = 19 \\;\Rightarrow\\; 3x = 15 \\;\Rightarrow\\; x = 5 \\]

First subtract 4 from both sides, then divide both by 3. You are peeling off operations in the reverse of the order in which they were applied, like popping a stack.

Two warnings:

- You may not divide by something that could be zero.
- If you multiply or divide an **inequality** by a negative number, it flips: \\( 2 < 3 \\) but \\( -2 > -3 \\).

## The rules for rearranging

| Rule | Name | Example |
|---|---|---|
| \\( a + b = b + a \\) | commutative | 2 + 3 = 3 + 2 |
| \\( (a + b) + c = a + (b + c) \\) | associative | (1+2)+3 = 1+(2+3) |
| \\( a(b + c) = ab + ac \\) | distributive | 2 × (3+4) = 6 + 8 |

These names return all over computer science. An operation that is **associative** can be split into chunks and computed on many machines, because the grouping does not matter. That one property is what makes parallel sums and MapReduce possible. Floating point addition is *not* associative, and that is why parallel sums give slightly different answers from run to run.

Using the distributive rule forwards is called expanding, and backwards is called factoring:

\\[ (a + b)^2 = a^2 + 2ab + b^2 \\qquad a^2 - b^2 = (a - b)(a + b) \\]

The second one is a real optimisation trick: it swaps two multiplications for one.

## Fractions

A fraction is a division that you have not done yet. To multiply, multiply the tops and the bottoms. To divide, flip the second and multiply. To add, first make the bottoms equal:

\\[ \frac{a}{b} + \frac{c}{d} = \frac{ad + bc}{bd} \\]

**Percentages** are fractions of 100, and most mistakes come from forgetting *of what*. If a price rises 50% and then falls 50%, it ends at 1.5 × 0.5 = 0.75 of the start. Ratios multiply. They do not add.

The same care applies to performance claims. "Twice as fast" means half the time. "50% faster" usually means 1.5 times the speed, which is 67% of the time, but many people use it to mean half the time. Ask for the numbers.

## Sigma notation is a for loop

\\[ \sum\_{i=1}^{n} i^2 = 1^2 + 2^2 + \dots + n^2 \\]

Read it as code: `i` starts at the number below, goes up to *and includes* the number above, and the body is added up.

```c
int total = 0;
for (int i = 1; i <= n; i++) total += i * i;
```

The capital pi, \\( \prod \\), is the same loop with multiplication. Constants can move out of the sum, exactly like moving a computation out of a loop: \\( \sum 5a_i = 5 \sum a_i \\).

One sum is worth knowing by heart:

\\[ \sum\_{i=1}^{n} i = \frac{n(n+1)}{2} \\]

To see why, write the numbers 1 to \\( n \\) in a row, and below them the same numbers backwards. Each of the \\( n \\) columns adds to \\( n + 1 \\). You counted everything twice, so halve it. This sum is the cost of every doubly nested loop where the inner loop starts at the outer index, and so it is the reason that comparing all pairs in a list is slow.

## Other notation you will meet

| Symbol | Read as | Meaning |
|---|---|---|
| \\( \lvert x \rvert \\) | absolute value | distance from zero |
| ⌊x⌋ | floor | round down to an integer: ⌊2.7⌋ = 2, ⌊−2.1⌋ = −3 |
| ⌈x⌉ | ceiling | round up |
| \\( x \bmod n \\) | x mod n | remainder after division |
| \\( x_i \\) | x sub i | `x[i]` |
| \\( x \approx y \\) | approximately equal | |
| \\( x \propto y \\) | proportional to | doubles when y doubles |
| \\( n! \\) | n factorial | \\( 1 \times 2 \times \dots \times n \\) |
| ≡, := | is defined as / equivalent to | depends on the author |
| Δx | delta x | a change in x |

Greek letters are only more variable names. By habit, ε (epsilon) is something very small, θ (theta) an angle or the parameters of a model, λ (lambda) a rate, μ (mu) an average, and σ (sigma) a spread.

## Solving quadratics

An equation with an \\( x^2 \\) term may have two solutions, one or none. For \\( ax^2 + bx + c = 0 \\):

\\[ x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a} \\]

The part under the root, \\( b^2 - 4ac \\), is the **discriminant**. Positive means two solutions, zero means one, negative means none among the real numbers. You will use exactly this to ask "does this ray of light hit this sphere?" Two solutions are the entry and exit points, and none means that it misses.

```c
#include <math.h>
#include <stdio.h>

/* Returns how many real solutions there are, and stores them in out. */
int solve_quadratic(double a, double b, double c, double out[2]) {
    double d = b * b - 4 * a * c;
    if (d < 0) return 0;
    double root = sqrt(d);
    out[0] = (-b - root) / (2 * a);
    out[1] = (-b + root) / (2 * a);
    return d == 0 ? 1 : 2;
}

int main(void) {
    double x[2];
    int n = solve_quadratic(1, -5, 6, x);
    printf("%d solutions: %g and %g\n", n, x[0], x[1]);
    printf("%d solutions\n", solve_quadratic(1, 0, 4, x));
}
```

```output
2 solutions: 2 and 3
0 solutions
```

## Jargon you can now read

| Term | Meaning |
|---|---|
| Integer, rational, real | Whole numbers, fractions, all points on the line |
| Commutative | The order of the two inputs does not matter |
| Associative | The grouping does not matter, so work can be split up |
| Coefficient | The number that multiplies a variable, like 3 in \\( 3x \\) |
| Polynomial | A sum of powers of x with coefficients |
| Closed form | A formula that gives the answer without a loop |
| Floor, ceiling | Round down, round up |

## Exercises

1. Solve \\( 7 - 2x = 1 \\).
2. Write \\( \sum\_{i=0}^{n-1} (2i + 1) \\) as a loop, compute it for n = 1 to 5, and guess a closed form.
3. A service handled 200 requests per second. After a change it handles 300. How much more throughput is that in percent, and how much less time does each request take, if they run one after another?
4. A list has 10,000 items, and a loop compares every pair once. How many comparisons is that?

<details><summary>Answers</summary>

1. Subtract 7: \\( -2x = -6 \\). Divide by −2: \\( x = 3 \\).
2. The results are 1, 4, 9, 16, 25, so the closed form is \\( n^2 \\). Check: \\( 2 \cdot \frac{(n-1)n}{2} + n = n^2 \\).
3. 50% more throughput. The time goes from 1/200 to 1/300 of a second, which is two thirds, so 33% less time.
4. The inner loop runs 9,999 + 9,998 + … + 0 times: 9,999 × 10,000 / 2 = 49,995,000.

</details>

## Going deeper

- Khan Academy, *Algebra 1* and *Algebra 2*, for practice. Skill comes from doing many small problems.
- *Mathematics for Computer Science*, Lehman, Leighton and Meyer. A free MIT textbook that goes well with this whole part.
