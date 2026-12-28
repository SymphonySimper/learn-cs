# Numerical simulation

Weather, crash tests, aeroplanes, bridges, vaccines, chips: much of modern engineering is calculated before it is built. This chapter shows the common foundation of **scientific computing**, and how to know whether you may believe a result.

## The pattern

1. Reality → equations (**model**).
2. Equations → a finite number of values (**discretise**).
3. Solve the resulting system.
4. How large is the error?

Two different questions: "Do I solve the equations correctly?" (**verification**) and "Are they the correct equations?" (**validation**). Both can go wrong.

## Derivatives on a grid

\\[ f'(x) \approx \frac{f(x+h) - f(x-h)}{2h}, \qquad f''(x) \approx \frac{f(x+h) - 2f(x) + f(x-h)}{h^2} \\]

The error falls with \\( h^2 \\) (from the Taylor series): half the step, a quarter of the error. But not without end: if \\( h \\) is too small, rounding errors take over.

```rust
fn main() {
    let exact = 1f64.cos();
    println!("   h      error of the derivative of sin at 1");
    for k in [1, 2, 3, 5, 7, 9, 11, 13] {
        let h = 10f64.powi(-k);
        let d = ((1.0 + h).sin() - (1.0 - h).sin()) / (2.0 * h);
        println!("1e-{k:<2}   {:.1e}", (d - exact).abs());
    }
}
```

```output
   h      error of the derivative of sin at 1
1e-1    9.0e-4
1e-2    9.0e-6
1e-3    9.0e-8
1e-5    1.1e-11
1e-7    1.9e-10
1e-9    3.0e-9
1e-11   1.2e-6
1e-13   1.8e-4
```

The result first gets better, and then worse. The best \\( h \\) lies near \\( \sqrt[3]{\varepsilon} \\). (**Automatic differentiation** from the machine learning part avoids the problem altogether.)

## Three kinds of equation

- **Diffusion** (heat): \\( u_t = \alpha u_{xx} \\). Everything evens out.
- **Waves**: \\( u_{tt} = c^2 u_{xx} \\). Information moves at speed \\( c \\).
- **Equilibrium** (Poisson): \\( \nabla^2 u = f \\). The final state; everything depends on everything.

```rust
fn heat(alpha_dt: f64, steps: usize) -> Vec<f64> {                  // dx = 1
    let mut u = vec![0.0; 21];
    u[10] = 1.0;
    for _ in 0..steps {
        let old = u.clone();
        for i in 1..20 { u[i] += alpha_dt * (old[i - 1] - 2.0 * old[i] + old[i + 1]); }
    }
    u
}
/// Implicit: solve (1 + 2a) u[i] - a (u[i-1] + u[i+1]) = old[i], a tridiagonal system, in O(n).
fn heat_implicit(a: f64, steps: usize) -> Vec<f64> {
    let mut u = vec![0.0; 21];
    u[10] = 1.0;
    for _ in 0..steps {
        let (mut c, mut d) = (vec![0.0; 21], u.clone());
        for i in 1..20 {                                            // forwards
            let m = 1.0 + 2.0 * a + a * c[i - 1];
            c[i] = -a / m;
            d[i] = (u[i] + a * d[i - 1]) / m;
        }
        for i in (1..20).rev() { u[i] = d[i] - c[i] * u[i + 1]; }   // backwards
    }
    u
}

fn main() {
    let show = |u: Vec<f64>| println!("   {:.2?}", &u[7..14]);
    println!("explicit, 0.4 per step");  show(heat(0.4, 20));
    println!("explicit, 0.6 per step");  show(heat(0.6, 20));
    println!("implicit, 6.0 per step");  show(heat_implicit(6.0, 2));
}
```

```output
explicit, 0.4 per step
   [0.08, 0.09, 0.10, 0.10, 0.10, 0.09, 0.08]
explicit, 0.6 per step
   [-61.89, 71.35, -77.43, 79.78, -77.43, 71.35, -61.89]
implicit, 6.0 per step
   [0.07, 0.08, 0.10, 0.10, 0.10, 0.08, 0.07]
```

At 0.6, it explodes. The explicit method requires \\( \alpha \Delta t / \Delta x^2 \le \frac12 \\). Grid twice as fine means *four* times as many steps. The implicit one is always stable. In return, each step solves a system of equations.

For waves: \\( c \\, \Delta t / \Delta x \le 1 \\) (**CFL condition**). In one step, information must not go further than the calculation can see.

## Large systems of equations

One million unknowns, but only 5 or 7 entries per row (**sparse**). Gauss elimination costs \\( n^3 \\) and fills the zeros. So:

- **Jacobi, Gauss–Seidel**: each cell = mean of its neighbours, repeat. Simple and slow, since information moves only one cell per round.
- **Conjugate gradients** (CG): much faster, for symmetric positive matrices. Requires only matrix × vector.
- **Multigrid**: fine errors on the fine grid, coarse ones on a coarse grid. \\( O(n) \\)! This is the most beautiful idea of the field.
- **Preconditioning**: reshape the problem first, so that it converges faster.

The **condition number** says how much a small error in the input gets amplified. At \\( 10^{12} \\), of 16 digits only 4 are left, whatever the algorithm.

## Grids and other methods

- **Finite differences**: regular grid. Simple.
- **Finite volumes**: count what flows through the faces. Conserves by construction; for flows.
- **Finite elements**: any shapes, triangles. For structures.
- **Spectral**: expand into waves (FFT). Extremely precise for smooth things; global weather.
- **Particles, Monte Carlo**: if there are many dimensions. Neutrons, finance, light.

## Chaos

Lorenz, 1961: he typed 0.506 instead of 0.506127, and after two simulated months the weather was entirely different. In **chaotic** systems, small differences grow exponentially. So the weather cannot be forecast for more than about two weeks, no matter how large the computer is.

What does work: an **ensemble**. Run 50 forecasts with slightly changed starts. If all say rain, it rains. If 30 of 50 do: "60%".

## Trust, but how?

1. A **known solution**: does it come out? (*Manufactured solutions*: choose a solution, and compute the matching right-hand side.)
2. **Order of convergence**: halve h, and calculate again. Does the error fall by the expected factor? The best test there is.
3. **Conserved quantities**: mass, energy.
4. **Symmetry**, limiting cases, units.
5. Compare with **measurement**, and with data that were *not* used for tuning.

## Data and models together

**Data assimilation**: a weather model runs along and is continuously corrected with measurements. The **Kalman filter** is the simplest form: weigh prediction and measurement by their uncertainty. It's in every GPS receiver, too.

**Learned models**: networks trained on 40 years of weather now predict it as well as the classic models, a thousand times faster. As *surrogates* they also replace expensive simulations when one has to try many variants.

## Tools

Python with NumPy/SciPy, Julia, Fortran (still!), PETSc, FEniCS, OpenFOAM. In the background, **BLAS** and **LAPACK** do the linear algebra. Never write the matrix multiplication yourself.

## Jargon you can now read

| Term | Meaning |
|---|---|
| ODE, PDE | Differential equation in one / several variables |
| Discretisation, stencil | Dividing up; pattern of neighbours |
| Order | Power by which the error falls |
| Truncation / round-off error | From the method / from the numbers |
| Stability, consistency, convergence | The first two give the third (Lax) |
| Sparse, SpMV | Nearly only zeros; matrix × vector |
| Condition number | Amplification of errors |
| HPC | High-performance computing |
| Digital twin | Running simulation of a real thing |

## Exercises

1. Extend the heat equation to 2D and draw a hot plate.
2. Measure the order: error of the derivative at h = 0.1 and 0.05.
3. Why does a grid twice as fine in 3D with an explicit method cost sixteen or thirty-two times as much?

<details><summary>Answers</summary>

2. The quotient is about 4, i.e. order 2.
3. 8 times as many cells, and for waves twice as many steps (16), for diffusion four times (32).

</details>

## Going deeper

- *Numerical Recipes*, Press et al. (for reading; take the code from libraries).
- *Computational Physics*, Mark Newman: with Python, very approachable.
- *Accuracy and Stability of Numerical Algorithms*, Nicholas Higham.
