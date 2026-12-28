# Probability

Computers are deterministic, but the world around them is not: users arrive when they like, disks fail, packets vanish, data is noisy. Probability is how to reason precisely about things you do not know.

## The basics

A **probability** is a number from 0 (impossible) to 1 (certain). The probabilities of all possible outcomes add to 1. If n outcomes are equally likely, an event has probability (outcomes in it) / n.

- **Not**: \\( P(\text{not } A) = 1 - P(A) \\). This is often the easy way. "At least one failure" is 1 − "no failure".
- **Or**: \\( P(A \text{ or } B) = P(A) + P(B) - P(A \text{ and } B) \\).
- **And**, if A and B are **independent** (one tells you nothing about the other): \\( P(A)P(B) \\).

*Example.* A page needs 100 services, each up 99.9% of the time, failing independently. The page works with probability \\( 0.999^{100} \approx 0.905 \\). Nearly one load in ten fails, though each part is excellent. This is the central problem of large systems.

*Turned round:* a file is stored on 3 disks, each lost with a chance of 1% per year. If they are independent, all three are lost with a chance of 0.000001. But are they independent? The same rack, the same power supply, the same bug, the same factory batch: failures come together. **Assuming independence is the most dangerous step in reliability arithmetic.**

## Conditional probability

\\( P(A \mid B) \\) is the probability of A **given** that B happened. You shrink the world to the cases where B is true:

\\[ P(A \mid B) = \frac{P(A \text{ and } B)}{P(B)} \\]

\\( P(A \mid B) \\) and \\( P(B \mid A) \\) are different things. Nearly all people in hospital with malaria have a fever. Few people with a fever have malaria.

## Bayes' theorem

It turns one into the other:

\\[ P(H \mid E) = \frac{P(E \mid H) \\, P(H)}{P(E)} \\]

H is a hypothesis and E is evidence. \\( P(H) \\) is the **prior**, what you believed before. \\( P(H \mid E) \\) is the **posterior**, what you should believe now.

*Example.* One login in 10,000 is an attack. Your detector catches 99% of attacks, and wrongly flags 1% of normal logins. An alarm goes off. How likely is an attack? Count a million logins:

| | Alarm | No alarm |
|---|---|---|
| 100 attacks | 99 | 1 |
| 999,900 normal | 9,999 | 989,901 |

Of 10,098 alarms, 99 are real: about 1%. The detector is "99% accurate" and 99 of 100 alarms are false. Ignoring how rare the thing is, is the **base rate fallacy**. It is why alerting is hard, and why mass screening needs care.

## Random variables

A **random variable** is a number that depends on chance, and its **distribution** says how likely each value is.

The **expected value**, or mean, is the average weighted by probability:

\\[ E[X] = \sum_x x \cdot P(X = x) \\]

For a die: (1+2+3+4+5+6)/6 = 3.5. You never roll it. It is the long-run average.

**Expectations always add**: \\( E[X + Y] = E[X] + E[Y] \\), even when X and Y are dependent. This **linearity of expectation** makes hard problems easy. *How many people get their own hat back, if n hats are handed out at random?* Each has a chance of 1/n, and there are n of them, so 1 on average, for any n.

The **variance** measures spread: the average squared distance from the mean. Its square root is the **standard deviation** σ, in the same units as the data. Variances of *independent* variables add. So the standard deviation of a sum of n similar things grows like \\( \sqrt{n} \\), while the sum itself grows like n. Large systems are therefore *relatively* smoother than small ones, and that is why cloud providers can share hardware between many customers.

## Distributions worth knowing

| Distribution | Describes | Mean |
|---|---|---|
| Uniform | All values equally likely | the middle |
| Bernoulli(p) | One yes/no trial | p |
| Binomial(n, p) | Successes in n trials | np |
| Geometric(p) | Trials until the first success | 1/p |
| Poisson(λ) | Events in a fixed time, when they are independent | λ |
| Exponential(λ) | Waiting time between such events | 1/λ |
| Normal(μ, σ) | Sums of many small effects | μ |
| Power law | Sizes of cities, files, followings | sometimes infinite! |

**Normal** (the bell curve, or **Gaussian**): 68% of values are within 1σ of the mean, 95% within 2σ, and 99.7% within 3σ. The **central limit theorem** says why it is everywhere: add up many independent things of nearly any kind, and the sum looks normal.

**Exponential** is **memoryless**: if a bus comes on average every 10 minutes, at random, and you have waited 9 minutes, your expected wait is still 10 minutes.

**Heavy tails.** In a power law, extreme values are far more common than a bell curve allows. Response times, file sizes and popularity are like this. The mean then tells you little, and one giant outlier can dominate everything. Do not describe such data by a mean and a standard deviation.

## The law of large numbers

Averages settle down as you collect more. The error of an average of n samples shrinks like \\( \sigma/\sqrt{n} \\). To halve it, you need four times the data.

It does **not** say that luck evens out. After five heads in a row, a fair coin is still fifty-fifty. Believing otherwise is the **gambler's fallacy**. Past luck is not corrected. It is diluted.

## Simulating instead of solving

When the algebra gets hard, let the computer roll the dice. The Monty Hall problem: a prize is behind one of three doors. You pick one. The host, who knows where the prize is, opens another one that is empty. Should you switch?

```c
#include <stdint.h>
#include <stdio.h>

static uint64_t state = 42;
uint64_t next(void) {                  /* splitmix64, a small good generator */
    uint64_t z = (state += 0x9e3779b97f4a7c15);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9;
    z = (z ^ (z >> 27)) * 0x94d049bb133111eb;
    return z ^ (z >> 31);
}

int main(void) {
    int stay = 0, swap = 0, n = 1000000;
    for (int i = 0; i < n; i++) {
        int prize = next() % 3, pick = next() % 3;
        /* The host always opens an empty door, so switching wins
           exactly when the first pick was wrong. */
        if (pick == prize) stay++; else swap++;
    }
    printf("stay %.3f, switch %.3f\n", stay / (double)n, swap / (double)n);
}
```

```output
stay 0.334, switch 0.666
```

Switch. Your first pick is right 1 time in 3, and nothing the host does changes that.

A **pseudorandom** generator like this one is a fixed function: the same **seed** gives the same sequence. That is good for tests and games. For passwords and keys, always use the operating system's cryptographic generator, whose output nobody can predict.

## Markov chains

A **Markov chain** moves between states at random, and the next state depends only on the current one, not on how you got there. A table of transition probabilities, a matrix, describes it fully. After many steps, most chains settle into a fixed **stationary distribution**, which is an eigenvector of that matrix. PageRank was one. A language model that picks the next word from only the last word is another.

## Queues

Things that arrive at random and must be served one at a time form a queue. Let ρ (rho) be the **utilisation**: the fraction of time the server is busy. In the simplest model, the average time in the system is

\\[ \frac{\text{service time}}{1 - \rho} \\]

| Utilisation | Time, compared with an idle system |
|---|---|
| 50% | 2 × |
| 80% | 5 × |
| 90% | 10 × |
| 99% | 100 × |

This is one of the most useful curves in engineering. A system at 95% load is not "nearly full but fine". It is on a cliff.

**Little's law** needs hardly any assumptions: *items in the system = arrival rate × time each spends there.* With 200 requests per second at 0.5 seconds each, 100 are in progress at any moment, so you need at least 100 workers or connections.

## Jargon you can now read

| Term | Meaning |
|---|---|
| i.i.d. | Independent and identically distributed: separate draws from the same source |
| Prior, posterior | Belief before and after the evidence |
| Expected value | The long-run average |
| Variance, standard deviation | Measures of spread |
| Long tail, heavy tail | Extreme values are fairly common |
| Stochastic | Random |
| Deterministic | Same input, same result |
| Utilisation | How busy something is, from 0 to 1 |
| Markov property | The future depends only on the present state |

## Exercises

1. A test suite has 500 tests, and each fails by chance 0.1% of the time. How often is the build red for no reason?
2. A request is sent to 100 servers and waits for the slowest. Each is slow 1% of the time. How often is the request slow?
3. Two children, at least one is a boy. Assume that boys and girls are equally likely. What is the chance that both are boys?
4. You have a coin of unknown bias. How can you make a fair decision with it?

<details><summary>Answers</summary>

1. \\( 1 - 0.999^{500} \approx 39\\% \\). This is why flaky tests must be fixed.
2. \\( 1 - 0.99^{100} \approx 63\\% \\). This is called **tail latency amplification**.
3. 1/3. The equally likely cases are BB, BG and GB. (If you learned instead that the *older* one is a boy, it would be 1/2.)
4. Flip twice. Heads-tails means yes, tails-heads means no, and otherwise start again. Both orders have probability p(1 − p). The trick is von Neumann's.

</details>

## Going deeper

- *Introduction to Probability*, Blitzstein and Hwang. A free book, with lectures (Harvard Stat 110).
- *Fooled by Randomness*, Nassim Taleb, on heavy tails outside of textbooks.
