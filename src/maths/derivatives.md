# Calculus: derivatives

Calculus is about change. A derivative answers: **if I nudge the input a little, how much does the output move?** Physics engines, animation and all of deep learning rest on that question.

## Speed as a slope

Your position at time t is \\( x(t) \\). The average speed over a short time h is distance over time:

\\[ \frac{x(t+h) - x(t)}{h} \\]

Now let h shrink. The value it approaches is the **derivative**, the speed at that instant:

\\[ x'(t) = \frac{dx}{dt} = \lim_{h \to 0} \frac{x(t+h) - x(t)}{h} \\]

"\\( \lim \\)" is the **limit**: what the expression gets arbitrarily close to. We never divide by zero. We ask where the values are heading.

On a graph, the derivative is the slope. Zoom in far enough on a smooth curve and it looks like a straight line. The derivative is the slope of that line.

*Example.* \\( f(x) = x^2 \\):

\\[ \frac{(x+h)^2 - x^2}{h} = \frac{2xh + h^2}{h} = 2x + h \\;\to\\; 2x \\]

At x = 3 the slope is 6: near 3, nudging x by 0.01 moves the result by about 0.06. Indeed 3.01² = 9.0601.

## The notation

\\( f'(x) \\), \\( \frac{df}{dx} \\) and \\( \dot{x} \\) (a dot, for change over time) all mean the derivative. Read \\( \frac{df}{dx} \\) as "how much f changes, per change in x". It behaves much like a fraction, which is no accident.

The second derivative is the change of the change. From position you get **velocity**, and from velocity **acceleration**.

## Rules

You rarely use the definition. A few rules cover nearly everything:

| Function | Derivative |
|---|---|
| constant | 0 |
| \\( x^n \\) | \\( n x^{n-1} \\) |
| \\( e^x \\) | \\( e^x \\) |
| \\( \ln x \\) | \\( 1/x \\) |
| \\( \sin x \\) | \\( \cos x \\) |
| \\( \cos x \\) | \\( -\sin x \\) |
| \\( f + g \\) | \\( f' + g' \\) |
| \\( c \cdot f \\) | \\( c \cdot f' \\) |
| \\( f \cdot g \\) | \\( f'g + fg' \\) |

Note \\( e^x \\): the function that equals its own slope. Whatever grows in proportion to its size (populations, interest, epidemics) is an exponential.

## The chain rule

What if functions are nested, \\( f(g(x)) \\)? Imagine that you nudge x a little. That moves g by \\( g' \\) times as much. That in turn moves f by \\( f' \\) times *that*. So the rates multiply:

\\[ \frac{df}{dx} = \frac{df}{dg} \cdot \frac{dg}{dx} \\]

If a car uses 0.1 litres per kilometre and goes 80 kilometres per hour, it uses 8 litres per hour.

*Example.* \\( (3x + 1)^2 \\): the outer slope is \\( 2(3x+1) \\) and the inner is 3, so the result is \\( 6(3x+1) \\).

**This one rule is what trains neural networks.** A network is hundreds of nested functions. Backpropagation is the chain rule, applied from the output back to the input, with the intermediate results stored so that nothing is computed twice.

## Many inputs: gradients

Most functions have more than one input. The **partial derivative** \\( \frac{\partial f}{\partial x} \\) is the slope when you nudge only x and hold the others fixed. Collect all of them into a vector and you have the **gradient**:

\\[ \nabla f = \left( \frac{\partial f}{\partial x}, \frac{\partial f}{\partial y}, \dots \right) \\]

If f is the height of a landscape, the gradient points **straight uphill**, and its length is how steep it is. Why does it point uphill? Stepping in direction d changes f by the dot product \\( \nabla f \cdot d \\), and a dot product is largest when both point the same way.

So to make f *smaller*, step against the gradient. That is **gradient descent**, and it is how every modern AI model is trained:

\\[ x \leftarrow x - \eta \nabla f(x) \\]

η (eta) is the **learning rate**, the step size.

If the output is a vector too, all the partial derivatives form a matrix, the **Jacobian**. The matrix of second derivatives is the **Hessian**, which describes how the landscape curves.

## Finding the bottom

At the lowest point of a smooth curve the slope is zero. So to find a minimum, solve \\( f'(x) = 0 \\). The slope is also zero at a maximum, and at a flat spot in between (a **saddle point** in higher dimensions). The second derivative tells them apart: positive means the curve bends upwards like a bowl, so it is a minimum.

*Example.* You cache items for time T. Staleness costs you \\( aT \\), and refreshing costs \\( b/T \\). The total \\( aT + b/T \\) has slope \\( a - b/T^2 \\), which is zero at \\( T = \sqrt{b/a} \\). Square roots like this appear often when two costs pull in opposite directions.

## Derivatives in code

There are three ways to get one:

1. **Numerically**: compute \\( (f(x+h) - f(x-h)) / 2h \\) with a small h. Easy, but it is inexact, and it costs two evaluations per input. Too small an h makes it *worse*, because of rounding.
2. **Symbolically**: apply the rules to the formula.
3. **Automatically**: let the program carry the derivative along with each value, and apply the chain rule at each operation. It is exact, and it is what PyTorch and JAX do.

The third way takes surprisingly little code. A **dual number** holds a value and its slope:

```c
#include <math.h>
#include <stdio.h>

typedef struct { double value, slope; } Dual;

Dual add(Dual a, Dual b) { return (Dual){a.value + b.value, a.slope + b.slope}; }
Dual mul(Dual a, Dual b) {
    return (Dual){a.value * b.value, a.slope * b.value + a.value * b.slope};
}
Dual dsin(Dual a) { return (Dual){sin(a.value), cos(a.value) * a.slope}; }

/* f(x) = x * sin(x*x) + x */
Dual f(Dual x) { return add(mul(x, dsin(mul(x, x))), x); }
double plain(double x) { return x * sin(x * x) + x; }

int main(void) {
    Dual x = {1.5, 1.0};                 /* dx/dx = 1 */
    printf("automatic: %.10f\n", f(x).slope);
    for (double h = 1e-2; h > 1e-14; h /= 1e4) {
        double s = (plain(1.5 + h) - plain(1.5 - h)) / (2 * h);
        printf("h = %.0e: %.10f\n", h, s);
    }
}
```

```output
automatic: -1.0487081054
h = 1e-02: -1.0490470732
h = 1e-06: -1.0487081052
h = 1e-10: -1.0487077873
```

See how the numerical result first gets better and then worse. The next part of the book explains why.

This version is called **forward mode**. It finds the slope for one input at a time. Neural networks have billions of inputs (the weights) and one output (the error), so they use **reverse mode**, which finds all slopes in a single backward pass. You will build that in the machine learning part.

## Approximating functions

If you know the value and the slopes at one point, you can predict nearby:

\\[ f(x + h) \approx f(x) + h f'(x) + \frac{h^2}{2} f''(x) + \dots \\]

This is the **Taylor series**. The first two terms, "pretend that it is a straight line", are used everywhere, from physics engines to error estimates. For small x: \\( \sin x \approx x \\), \\( e^x \approx 1 + x \\), \\( \ln(1+x) \approx x \\).

## Jargon you can now read

| Term | Meaning |
|---|---|
| Derivative | Rate of change, the slope |
| Differentiable | Smooth enough to have a slope |
| Gradient | The vector of all partial derivatives; points uphill |
| Jacobian, Hessian | Matrices of first and second derivatives |
| Autodiff | Computing exact derivatives by following the program |
| Backpropagation | Reverse-mode autodiff in a neural network |
| Saddle point | Flat, but neither top nor bottom |
| Closed-form solution | Found by algebra instead of by iterating |

## Exercises

1. Differentiate \\( 4x^3 - 2x + 7 \\).
2. Differentiate \\( e^{-x^2} \\).
3. The logistic function is \\( \sigma(x) = 1/(1+e^{-x}) \\). Show that its derivative is \\( \sigma(1-\sigma) \\).
4. What is the gradient of \\( f(x,y) = x^2 + 3y^2 \\) at (1, 1)? In which direction would you step to go down?
5. A ball's height is \\( 20t - 5t^2 \\) metres. When is it highest?

<details><summary>Answers</summary>

1. \\( 12x^2 - 2 \\).
2. Chain rule: \\( -2x e^{-x^2} \\).
3. Write it as \\( (1+e^{-x})^{-1} \\). The derivative is \\( e^{-x} / (1+e^{-x})^2 \\), which is \\( \frac{1}{1+e^{-x}} \cdot \frac{e^{-x}}{1+e^{-x}} \\), and the second factor is 1 − σ.
4. (2x, 6y) = (2, 6). Step along (−2, −6).
5. The speed is \\( 20 - 10t \\), which is zero at t = 2 seconds.

</details>

## Going deeper

- 3Blue1Brown, *Essence of Calculus*.
- *Calculus Made Easy*, Silvanus Thompson (1910). Free, and still one of the friendliest.
