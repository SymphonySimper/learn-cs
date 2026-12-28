# Calculus: integrals, series and differential equations

Derivatives take things apart into rates. Integrals put them back together.

## The integral is a sum

You know the speed of a car at each moment. How far did it go? Cut the time into tiny slices, multiply each speed by the length of the slice, and add up:

\\[ \int_a^b v(t)\\, dt \approx \sum_i v(t_i) \Delta t \\]

As the slices shrink, the sum approaches the **integral**. The sign ∫ is a stretched S, for sum, and dt is the width of a slice. On a graph, it is the area under the curve.

When you see an integral in a paper, translate it to "add up, over all …". The famous **rendering equation** says that the light leaving a point is the sum, over all directions, of the light arriving from there times how much is reflected. The integral sign should not scare you away from so simple an idea.

## The fundamental theorem

Adding up the rates of change gives the total change:

\\[ \int_a^b f'(x)\\, dx = f(b) - f(a) \\]

So integration undoes differentiation. To integrate f, find a function F whose derivative is f (an **antiderivative**), and subtract. Since \\( x^3/3 \\) has derivative \\( x^2 \\):

\\[ \int_0^3 x^2\\, dx = \frac{3^3}{3} - 0 = 9 \\]

An indefinite integral, without bounds, has an unknown constant: \\( \int x^2 dx = x^3/3 + C \\). If you know only the speed, you cannot know where the car started.

Many functions have no neat antiderivative. The bell curve \\( e^{-x^2} \\) is the famous one. Then we use a computer.

## Integrating with a computer

The **midpoint rule** adds up rectangles. The **trapezoid rule** uses slanted tops. **Simpson's rule** fits parabolas. Better rules need fewer slices:

```c
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

double f(double x) { return exp(-x * x); }

int main(void) {
    double exact = 0.7468241328124271;          /* from 0 to 1 */
    for (int n = 10; n <= 1000; n *= 10) {
        double h = 1.0 / n, mid = 0, simpson = f(0) + f(1);
        for (int i = 0; i < n; i++) mid += f((i + 0.5) * h) * h;
        for (int i = 1; i < n; i++) simpson += (i % 2 ? 4 : 2) * f(i * h);
        simpson *= h / 3;
        srand(1);
        double random = 0;
        for (int i = 0; i < n; i++) random += f(rand() / (double)RAND_MAX) / n;
        printf("n=%4d  midpoint %.0e  simpson %.0e  random %.0e\n", n,
               fabs(mid - exact), fabs(simpson - exact), fabs(random - exact));
    }
}
```

```text,sample
n=  10  midpoint 3e-04  simpson 8e-07  random 5e-02
n= 100  midpoint 3e-06  simpson 8e-11  random 3e-02
n=1000  midpoint 3e-08  simpson 9e-15  random 5e-03
```

The last column shows the error of simply picking random points and averaging, which is **Monte Carlo integration**. (Your exact numbers for it depend on your C library.) It looks terrible: its error shrinks only as \\( 1/\sqrt{n} \\), so ten times the accuracy needs a hundred times the points.

Its strength is that this does not depend on the number of dimensions. A grid with 100 points per axis in 10 dimensions needs 10²⁰ points. Random points do not care. That is why films are rendered with Monte Carlo, and why unfinished renders look grainy. The grain is the error.

## Infinite sums

An infinite sum can have a finite value: ½ + ¼ + ⅛ + … = 1. Then the series **converges**. Otherwise it **diverges**. The one to remember is the **geometric series**, for \\( \lvert r \rvert < 1 \\):

\\[ 1 + r + r^2 + r^3 + \dots = \frac{1}{1-r} \\]

Uses:

- A growing array that doubles when full copies n + n/2 + n/4 + … < 2n items altogether. So appending is cheap on average.
- If each request fails with chance p and you retry until it works, you send \\( 1/(1-p) \\) requests on average. At 50% failures the load doubles, exactly when the server can least stand it.

The **harmonic series** 1 + ½ + ⅓ + … + 1/n diverges, but slowly: it is about \\( \ln n \\). It turns up in the analysis of quicksort, and in caches where a few items are far more popular than the rest.

## Differential equations

Often you know a rule for change, and want the behaviour that follows. That is a **differential equation**.

**Growth and decay.** The rate is proportional to the amount: \\( x' = kx \\). The solution is \\( x(t) = x_0 e^{kt} \\). Radioactivity, cooling coffee, and smoothing in animations are all this equation with a negative k.

**A spring.** Force pulls back in proportion to the distance: \\( x'' = -\omega^2 x \\). What function, differentiated twice, gives its own negative? Sine and cosine do. So springs oscillate.

**With friction**, the equation is \\( x'' = -\omega^2 x - 2\zeta\omega x' \\). The number ζ (zeta) is the **damping ratio**. Below 1, it overshoots and wobbles (**underdamped**). Above 1, it creeps (**overdamped**). At exactly 1, it arrives as fast as possible without overshooting (**critically damped**). Every spring animation in a user interface library is this equation, and "stiffness" and "damping" are its two settings.

Most equations have no neat solution, so we step through time. The simplest way is **Euler's method**: pretend that the rate stays constant for a short step.

```c
#include <math.h>
#include <stdio.h>

int main(void) {
    /* x' = -x, starting at 1. The exact answer at t = 2 is e^-2. */
    double steps[] = {0.5, 0.1, 0.01};
    for (int i = 0; i < 3; i++) {
        double x = 1, h = steps[i];
        for (int n = (int)round(2 / h); n > 0; n--) x += h * -x;
        printf("step %.2f: %.5f\n", h, x);
    }
    printf("exact:     %.5f\n", exp(-2));

    double x = 1;                      /* a step that is far too large */
    for (int n = 0; n < 6; n++) { x += 2.5 * -x; printf("%.1f ", x); }
    printf("\n");
}
```

```output
step 0.50: 0.06250
step 0.10: 0.12158
step 0.01: 0.13398
exact:     0.13534
-1.5 2.2 -3.4 5.1 -7.6 11.4
```

Look at the last line. The true answer fades to zero, and the simulation explodes. Each step multiplies by \\( 1 - 2.5 = -1.5 \\), which is larger than 1 in size. This is why physics in games goes crazy when the frame rate drops. The physics part is largely about doing better.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Integral | A sum of infinitely many tiny pieces; area under a curve |
| Antiderivative | A function whose derivative is the given one |
| Converge, diverge | Settle at a value, or not |
| Monte Carlo | Estimating something by random sampling |
| Curse of dimensionality | Grids and distances break down as dimensions grow |
| ODE | Ordinary differential equation: one variable, usually time |
| PDE | Partial differential equation: several variables, as in fluids and heat |
| Numerically unstable | Small errors grow until they dominate |
| Critically damped | Gets there fast, without overshoot |

## Exercises

1. A server's traffic is \\( 100 + 20t \\) requests per second, for t from 0 to 10 seconds. How many requests is that in total?
2. Each hop of a message is forwarded to 0.8 new machines on average. How many machines does one message reach in the end?
3. For \\( x' = -kx \\) with Euler's method, which step sizes h keep the simulation from exploding?
4. Your UI moves a panel with `x += (target - x) * 0.1` once per frame. Why does it feel different on a 144 Hz screen? What is the correct factor for a frame of length dt?

<details><summary>Answers</summary>

1. \\( 100 \cdot 10 + 10 \cdot 10^2 = 2000 \\).
2. 1 / (1 − 0.8) = 5, counting the first. At 1.0 or above, it never ends. That is a broadcast storm.
3. Each step multiplies by \\( 1 - hk \\). Its size stays at most 1 when \\( h \le 2/k \\).
4. The factor applies per frame, so more frames means faster movement. The panel follows \\( x' = k(\text{target} - x) \\), and the exact factor is \\( 1 - e^{-k\\,dt} \\).

</details>

## Going deeper

- 3Blue1Brown, *Differential Equations* series.
- *Nonlinear Dynamics and Chaos*, Steven Strogatz. A joy to read.
