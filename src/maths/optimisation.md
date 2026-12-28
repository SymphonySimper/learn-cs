# Optimisation

Many problems have the form: *choose x so that f(x) is as small as possible, while obeying some rules.* The cheapest route, the best schedule, the weights of a neural network, the most stable stacking of boxes in a game. **Optimisation** is the theory of finding such an x.

Vocabulary: f is the **objective**, or in machine learning the **loss** or **cost**. The rules are **constraints**. An x that obeys them is **feasible**. To maximise f, minimise −f.

## Landscapes

Picture f as a landscape and yourself in fog, able to feel only the slope under your feet. You want the lowest point.

- A **global minimum** is the lowest of all.
- A **local minimum** is lower than everything near it.

If the landscape is a single bowl, walking downhill always leads to the bottom. Such functions are **convex**: the straight line between any two points of the graph never goes below the graph. Linear regression is convex. For convex problems, "find the best" is practically solved. For others, there is no guarantee in general.

## Gradient descent

\\[ x\_{t+1} = x_t - \eta \nabla f(x_t) \\]

Everything depends on the step size η. Too small, and it takes for ever. Too large, and it jumps across the valley, higher each time.

```c
#include <math.h>
#include <stdio.h>

int main(void) {
    /* f(x, y) = x*x + 25*y*y: a long, narrow valley. */
    double rates[] = {0.01, 0.038, 0.041};
    for (int i = 0; i < 3; i++) {
        double x = 10, y = 1;
        for (int t = 0; t < 100; t++) {
            x -= rates[i] * 2 * x;
            y -= rates[i] * 50 * y;
        }
        printf("rate %.3f: x = %.4f, y = %.4f\n", rates[i], x, y);
    }

    double x = 10, y = 1, vx = 0, vy = 0;          /* with momentum */
    for (int t = 0; t < 100; t++) {
        vx = 0.8 * vx - 0.03 * 2 * x;
        vy = 0.8 * vy - 0.03 * 50 * y;
        x += vx;
        y += vy;
    }
    printf("momentum:   x = %.4f, y = %.4f\n", x, y);
}
```

```output
rate 0.010: x = 1.3262, y = 0.0000
rate 0.038: x = 0.0037, y = 0.0000
rate 0.041: x = 0.0019, y = 131.5013
momentum:   x = -0.0001, y = -0.0000
```

The steep direction (y) limits the step, and the flat one (x) needs a large step. That conflict is the main difficulty of training, and it is the ill-conditioning from linear algebra again. **Momentum** helps: like a heavy ball, it averages out the zigzag and builds up speed along the valley.

**Stochastic gradient descent** (SGD) estimates the slope from a small random sample (a **mini-batch**) instead of all the data. The steps are noisy but thousands of times cheaper, and the noise even helps to escape bad spots. **Adam**, the usual choice for deep learning, combines momentum with a separate step size for each parameter.

**Newton's method** also uses the curvature: \\( x - f'(x)/f''(x) \\). Near the solution it doubles the number of correct digits with each step. For many variables it needs the Hessian matrix, which is too big for neural networks.

The same name is used for finding zeros: \\( x - f(x)/f'(x) \\). Applied to \\( x^2 - a \\), it gives a square root algorithm that the Babylonians knew: average x and a/x.

## Constraints

How can you minimise f(x, y) if you must stay on a curve \\( g(x,y) = 0 \\)? At the best point, you cannot improve by sliding along the curve. So the gradient of f has no part along it, and must be parallel to the gradient of g:

\\[ \nabla f = \lambda \nabla g \\]

λ is a **Lagrange multiplier**. It has a meaning: how much the best value would improve if the rule were relaxed a little. Economists call it a **shadow price**. A physics engine computes exactly such numbers: they are the contact forces that keep boxes from sinking into the floor.

A simpler trick is a **penalty**: allow breaking the rule, but add a cost for it. **Regularisation** in machine learning is a penalty on large weights.

## Linear programming

If the objective and all constraints are linear, the problem is a **linear program** (LP):

> A factory makes chairs (profit 30) and tables (profit 50). A chair needs 1 hour and 2 planks, a table 2 hours and 3 planks. There are 40 hours and 70 planks.

The feasible points form a shape with flat sides, a **polytope**, and the best value is always at a corner. The **simplex** algorithm walks from corner to better corner. Solvers handle millions of variables.

If the variables must be whole numbers (**integer programming**), it becomes much harder in theory, because you cannot slide smoothly any more. Good solvers still manage many real cases, by solving the relaxed problem and splitting into branches (**branch and bound**). Airline schedules, warehouse layouts and shift plans are made this way. **SAT** and **SMT solvers** are relatives for logical constraints, and package managers use them to choose versions.

## When there is no slope

If f is a black box, or jumps, gradients do not help. Then use **heuristics**, methods that often work but promise nothing:

- **Hill climbing**: try a small change, and keep it if it is better.
- **Random restarts**: do it from many starting points.
- **Simulated annealing**: sometimes accept a worse step, often at first and rarely later. This lets you escape local minima. The name comes from cooling metal slowly.
- **Genetic algorithms**: keep a population, combine and mutate the best.
- **Bayesian optimisation**: for when each try is expensive, such as training a model. Build a cheap guess of f, and try where it looks promising or unknown.

The tension between using what works and trying something new is **exploration versus exploitation**, and it returns in reinforcement learning.

## Choosing the objective

The hardest part is often to say what you want. An optimiser gives you exactly what you asked for. Minimise the average response time and it may reject the slow requests. Maximise clicks and you get clickbait. **Goodhart's law:** when a measure becomes a target, it stops being a good measure.

If you have several goals, there may be no single best. An option is **Pareto optimal** if you cannot improve one goal without making another worse. The set of these is the **Pareto front**. Everything not on it is worse in all respects than something else. "These three databases are all on the Pareto front" means that the choice depends on what you value.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Objective, loss, cost | What you minimise |
| Convex | Shaped like one bowl: every local minimum is global |
| Learning rate | Step size |
| SGD, Adam | Gradient descent on small samples; the same with per-parameter steps |
| Heuristic | A method that usually works, without a guarantee |
| Local optimum | Better than its neighbours, perhaps not the best. "Stuck in a local optimum" |
| Constraint satisfaction | Finding any x that obeys all rules |
| Pareto front | The options that are not beaten in all respects |
| Hyperparameter | A setting of the method itself, like the learning rate |

## Exercises

1. In the program above, why does a rate of 0.041 fail? Find the exact limit.
2. Use Newton's method to compute √2, starting from 1. Do three steps.
3. Solve the factory problem by checking the corners.
4. Your team is measured by the number of tickets closed. What will happen?

<details><summary>Answers</summary>

1. y is multiplied by \\( 1 - 50\eta \\) in each step. Its size exceeds 1 when η > 2/50 = 0.04.
2. 1 → 1.5 → 1.41667 → 1.414216. The true value is 1.414214.
3. Corners: (0, 0), (35, 0), (0, 20), and where \\( x + 2y = 40 \\) meets \\( 2x + 3y = 70 \\), which is (20, 10). Profits: 0, 1050, 1000 and 1100. So 20 chairs and 10 tables.
4. Goodhart: many tiny tickets, and hard problems left lying.

</details>

## Going deeper

- *Convex Optimization*, Boyd and Vandenberghe. Free online, with lectures.
- "Why Momentum Really Works", an interactive article on distill.pub.
- *Algorithms for Optimization*, Kochenderfer and Wheeler. Free PDF.
