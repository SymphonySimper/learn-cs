# Number theory and modular arithmetic

Number theory studies whole numbers. For two thousand years it was admired for being useless. Then it turned out to protect every private message on the internet. It also explains integer overflow, hash tables, checksums and random number generators.

## Division with remainder

For any integer a and any positive n there are exactly one quotient q and one remainder r with

\\[ a = qn + r, \quad 0 \le r < n \\]

We write \\( r = a \bmod n \\). If r is 0, we say n **divides** a, written \\( n \mid a \\).

**A trap:** in C, Rust, Java and JavaScript, `-7 % 3` is `-1`, because they round the quotient towards zero. In Python it is `2`, which matches the mathematics. If you use `%` to wrap an index that can be negative, C gives you a negative index. Write `((a % n) + n) % n`, or in Rust `a.rem_euclid(n)`.

## Clock arithmetic

Four hours after 10 o'clock is 2 o'clock. A clock counts **modulo** 12: numbers that differ by a multiple of 12 are the same. We write

\\[ 14 \equiv 2 \pmod{12} \\]

and say "14 is congruent to 2 modulo 12". This is an equivalence relation, and it works well with addition, subtraction and multiplication: you may reduce at any point and get the same result.

\\[ (a \cdot b) \bmod n = ((a \bmod n) \cdot (b \bmod n)) \bmod n \\]

So you can compute the last digit of a gigantic product by keeping only last digits.

**Your CPU does this already.** A 32-bit unsigned integer is arithmetic modulo \\( 2^{32} \\). Overflow is not random garbage. It is a clock with 4,294,967,296 hours. And −1 is the same as \\( 2^{32} - 1 \\), just as "one hour before midnight" is 11 o'clock. That is exactly how negative numbers are stored, as you will see in the next part.

Other uses:

- A hash table finds the bucket with `hash % buckets`.
- A ring buffer moves on with `(i + 1) % size`. If the size is a power of two, that is `(i + 1) & (size - 1)`, which is much cheaper than a division.
- The last digit of a credit card number is a checksum modulo 10 that catches typing errors.

## Greatest common divisor

The **gcd** of two numbers is the largest number that divides both. Euclid's algorithm is about 2300 years old and still the one we use. It rests on one fact: whatever divides a and b also divides \\( a \bmod b \\).

```c
#include <stdio.h>

long gcd(long a, long b) {
    while (b != 0) {
        long r = a % b;
        a = b;
        b = r;
    }
    return a;
}

int main(void) {
    printf("gcd(1920, 1080) = %ld\n", gcd(1920, 1080));
    printf("so the screen is %ld:%ld\n", 1920 / gcd(1920, 1080), 1080 / gcd(1920, 1080));
}
```

```output
gcd(1920, 1080) = 120
so the screen is 16:9
```

After every two steps the larger number has at least halved, so it takes about \\( \log n \\) steps. It works on numbers with thousands of digits, which matters for cryptography.

Two numbers with gcd 1 are called **coprime**. The least common multiple is \\( ab / \gcd(a,b) \\): two timers of 4 and 6 seconds fire together every 12.

## Primes

A **prime** has exactly two divisors, 1 and itself. Each whole number above 1 is a product of primes in exactly one way (the **fundamental theorem of arithmetic**).

To list primes, cross out multiples. This is the sieve of Eratosthenes:

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    enum { N = 60 };
    char composite[N + 1];
    memset(composite, 0, sizeof composite);
    for (int p = 2; p <= N; p++) {
        if (composite[p]) continue;
        printf("%d ", p);
        for (int m = p * p; m <= N; m += p) composite[m] = 1;
    }
    printf("\n");
}
```

```output
2 3 5 7 11 13 17 19 23 29 31 37 41 43 47 53 59
```

Why start at \\( p^2 \\)? A smaller multiple \\( kp \\) with \\( k < p \\) has a smaller prime factor, so it is already crossed out. For the same reason, to test whether n is prime you only need to try divisors up to \\( \sqrt{n} \\).

Primes near n are about \\( \ln n \\) apart on average. So to find a random 1024-bit prime, you try a few hundred random odd numbers and test each one with a fast probabilistic test (**Miller–Rabin**).

Here is the asymmetry that carries public-key cryptography:

- Multiplying two 1024-bit primes takes microseconds.
- Splitting the product into its primes again is **factoring**. No known method for ordinary computers does it in any reasonable time.

## Fast powers

Cryptography computes \\( a^e \bmod n \\), where e has hundreds of digits. Multiplying e times would outlive the universe. Squaring gets there fast, because \\( a^{16} \\) needs only four squarings. Use the bits of e to decide which powers to multiply in:

```c
#include <stdio.h>
#include <stdint.h>

uint64_t power_mod(uint64_t base, uint64_t exp, uint64_t n) {
    uint64_t result = 1;
    base %= n;
    while (exp > 0) {
        if (exp & 1) result = (unsigned __int128)result * base % n;
        base = (unsigned __int128)base * base % n;
        exp >>= 1;
    }
    return result;
}

int main(void) {
    printf("%lu\n", power_mod(7, 1000000000000ULL, 1000000007));
}
```

```output
978283177
```

That took 40 rounds instead of a trillion. The same trick, **exponentiation by squaring**, works for anything that is associative, including matrices.

The reverse question, "given a, n and \\( a^e \bmod n \\), what is e?", is the **discrete logarithm**. It too seems to be hard, and Diffie–Hellman key exchange rests on it.

## Inverses

You cannot divide on a clock, but often you can multiply by an **inverse**: a number b with \\( ab \equiv 1 \pmod n \\). Modulo 7, the inverse of 3 is 5, since 15 = 2 · 7 + 1. An inverse exists exactly when a and n are coprime. If n is prime, each number except 0 has one, and arithmetic modulo a prime then behaves like ordinary fractions. Such a system is a **finite field**.

The extended version of Euclid's algorithm finds inverses quickly.

**Fermat's little theorem:** if p is prime and does not divide a, then \\( a^{p-1} \equiv 1 \pmod p \\). **Euler's theorem** generalises it to any n that is coprime to a: \\( a^{\varphi(n)} \equiv 1 \pmod n \\), where \\( \varphi(n) \\) counts the numbers from 1 to n that are coprime to n. For a product of two primes, \\( \varphi(pq) = (p-1)(q-1) \\).

That is all the mathematics that RSA needs. If you pick e and d with \\( ed \equiv 1 \pmod{\varphi(n)} \\), then \\( (m^e)^d \equiv m \pmod n \\): one key undoes the other. To find d you need \\( \varphi(n) \\), and for that you need the secret primes.

## A word on groups and fields

When people say "group" in cryptography, they mean a set with one operation that is associative, has a neutral element, and where everything has an inverse. The integers modulo n under addition are a group. A **field** has both addition and multiplication (with division). The names let one proof cover many systems. Elliptic curve cryptography, for example, replaces multiplication modulo p by an operation on points of a curve. Both are groups, so the same protocol works.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Modulus | The size of the clock |
| Congruent | Same remainder |
| Coprime | No common factor except 1 |
| Factoring | Splitting a number into primes |
| Discrete logarithm | Finding the exponent, modulo n |
| Modular inverse | The number that undoes a multiplication |
| Finite field, GF(p) | Finitely many numbers with +, −, × and ÷ |
| Wraparound | Overflow in modular arithmetic |

## Exercises

1. It is Tuesday. Which day is it in 1000 days?
2. Compute \\( 3^{100} \bmod 7 \\) by hand.
3. A hash table has 1000 buckets, and all your keys are multiples of 100. How many buckets are used? What if there are 997 buckets?
4. RSA with p = 3, q = 11, e = 7: find d. Encrypt m = 2 and decrypt it again.

<details><summary>Answers</summary>

1. 1000 mod 7 = 6, so Monday.
2. By Fermat, \\( 3^6 \equiv 1 \\). 100 = 16 · 6 + 4, so it equals \\( 3^4 = 81 \equiv 4 \\).
3. Only 10. With 997, which is prime and so coprime to 100, all of them can be reached.
4. n = 33 and φ = 20. 7 · 3 = 21 ≡ 1, so d = 3. Encrypt: \\( 2^7 = 128 \equiv 29 \\). Decrypt: \\( 29^3 = 24389 \equiv 2 \pmod{33} \\).

</details>

## Going deeper

- *An Introduction to Mathematical Cryptography*, Hoffstein, Pipher and Silverman.
- Project Euler, a site with several hundred programming problems, many about number theory.
