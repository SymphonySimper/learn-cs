# Solving contacts and constraints

A crate lies on the floor. Gravity pulls, the floor holds. How strongly does it hold? Exactly as strongly as necessary, no more, no less. Finding out this "as strongly as necessary", for a thousand contacts that influence each other, is the heart of a physics engine.

## Constraint

A **constraint** is a condition: "these points stay together", "this distance is at least 0". There are two kinds:

- **Equality**: the points must stay together, as in a joint, a rod or a hinge.
- **Inequality**: this is a contact. It may push, and never pull.

## One impact

Two bodies, normal \\( n \\), relative velocity along the normal \\( v_n \\). We look for an impulse \\( j \\) so that afterwards \\( v_n' = -e \\, v_n \\), where \\( e \\) is the **restitution** (0 putty, 1 rubber ball):

\\[ j = \frac{-(1+e) \\, v_n}{\frac{1}{m_1} + \frac{1}{m_2} + \frac{(r_1 \times n)^2}{I_1} + \frac{(r_2 \times n)^2}{I_2}} \\]

The denominator is the inverse **effective mass**: how easily do the points give way? Apply \\( j \\) to one and \\( -j \\) to the other. Momentum is conserved automatically.

## Many at once: sequential impulses

If you solve contact A, contact B is disturbed again. An exact solution would be a large system of equations with conditions (**LCP**). The practical answer: go round and round, and it converges. That is **Gauss–Seidel** from numerics, and Erin Catto called it *sequential impulses*.

The most important detail: a contact may correct itself. The *total* impulse must be ≥ 0, not each single step. So add up the impulses, and clamp the total.

```rust
/// Crates in a pile, one dimension: velocities only. Contact i is below crate i.
fn solve(mass: &[f64], dt: f64, rounds: usize, warm: &mut [f64]) -> f64 {
    let mut v: Vec<f64> = mass.iter().map(|_| -10.0 * dt).collect();          // gravity has acted
    let apply = |v: &mut Vec<f64>, i: usize, j: f64| {
        v[i] += j / mass[i];
        if i > 0 { v[i - 1] -= j / mass[i - 1]; }                             // the floor does not move
    };
    for i in 0..mass.len() { apply(&mut v, i, warm[i]); }                     // start from last frame
    for _ in 0..rounds {
        for i in 0..mass.len() {
            let (below, inv_below) = if i > 0 { (v[i - 1], 1.0 / mass[i - 1]) } else { (0.0, 0.0) };
            let j = -(v[i] - below) / (1.0 / mass[i] + inv_below);
            let total = (warm[i] + j).max(0.0);                               // push only, never pull
            apply(&mut v, i, total - warm[i]);
            warm[i] = total;
        }
    }
    v.iter().fold(0.0, |worst, x| f64::max(worst, x.abs()))                   // should be 0
}

fn main() {
    let light_on_top = [1.0; 10];
    let mut heavy_on_top = light_on_top;
    heavy_on_top[9] = 100.0;
    for (name, pile) in [("equal crates", light_on_top), ("heavy on top", heavy_on_top)] {
        let mut cold = [0.0; 10];
        let mut warm = [0.0; 10];
        let mut error = 0.0;
        for _ in 0..60 { error = solve(&pile, 1.0 / 60.0, 8, &mut warm); }    // one second
        println!("{name}: cold start sinks at {:.4} m/s, warm start after 1 s {:.6}",
                 solve(&pile, 1.0 / 60.0, 8, &mut cold), error);
    }
}
```

```output
equal crates: cold start sinks at 0.1522 m/s, warm start after 1 s 0.000001
heavy on top: cold start sinks at 0.1663 m/s, warm start after 1 s 0.100315
```

**Warm starting**: begin with the results of the previous frame. Contacts hardly change, so the solution improves from frame to frame. This is what makes piles stable. (For it, you need to recognise contacts again.)

And the known weakness: **heavy things on light things**. Large mass ratios converge slowly. Keep them under 10:1, or take more *substeps*.

## Position errors

Solving velocities stops things from sinking *further*. Existing penetration remains. **Baumgarte**: add a little velocity outwards, \\( \beta \cdot \text{depth} / \Delta t \\), with \\( \beta \approx 0.2 \\). It brings in energy (things hop). Better: correct positions separately. A small tolerance (**slop**) of 5 mm is left, so that contacts do not flicker on and off.

## Friction

Coulomb's law says that friction works against the sliding, and is at most \\( \mu \\) × normal force. As a constraint: "relative velocity along the surface = 0", with the impulse limited to \\( \pm\mu j_n \\). If the limit holds, the crate stands (static), otherwise it slides. One clamp gives both.

## Joints

The same scheme every time: what must be zero?

- **Distance**: \\( |p_1 - p_2| = l \\)
- **Point (ball, hinge)**: \\( p_1 = p_2 \\)
- **Slider, weld, motor** (desired velocity with a maximum force), **limits**.

A **ragdoll** is 15 capsules with limited joints. A car is a box with four rays and springs.

## The other school: positions (PBD)

**Position-based dynamics** (Müller, 2006) does without velocities in the solver:

1. Predict: `p = x + v * dt`.
2. Move `p` until the constraints fit. (Several rounds.)
3. Derive: `v = (p - x) / dt`.

```rust
type V = (f32, f32);

fn main() {
    let n = 12;
    let mut x: Vec<V> = (0..n).map(|i| (i as f32, 0.0)).collect();     // a rope, held at both ends
    let mut v = vec![(0.0f32, 0.0f32); n];
    let (rest, dt) = (1.15, 1.0 / 60.0);
    for _ in 0..600 {
        let mut p: Vec<V> = (0..n).map(|i| if i == 0 || i == n - 1 { x[i] } else {
            (x[i].0 + v[i].0 * dt, x[i].1 + (v[i].1 - 10.0 * dt) * dt)
        }).collect();
        for _ in 0..30 { for i in 0..n - 1 {
            let (dx, dy) = (p[i + 1].0 - p[i].0, p[i + 1].1 - p[i].1);
            let length = dx.hypot(dy);
            let (wa, wb) = ((i > 0) as u8 as f32, (i + 1 < n - 1) as u8 as f32);   // fixed ends: 0
            let s = (length - rest) / length / (wa + wb);
            p[i] = (p[i].0 + dx * s * wa, p[i].1 + dy * s * wa);
            p[i + 1] = (p[i + 1].0 - dx * s * wb, p[i + 1].1 - dy * s * wb);
        } }
        for i in 0..n {
            v[i] = ((p[i].0 - x[i].0) / dt * 0.99, (p[i].1 - x[i].1) / dt * 0.99);
            x[i] = p[i];
        }
    }
    for row in 0..6 {
        println!("{}", (0..45).map(|c| if x.iter().any(|p| ((p.0 * 4.0).round(), (-p.1).round()) == (c as f32, row as f32))
                                       { 'o' } else { ' ' }).collect::<String>().trim_end());
    }
}
```

```output
o                                           o
   o                                     o
       o   o                     o   o
               o    o   o    o
```

Unconditionally stable, very simple: ropes, cloth, hair, soft bodies, all with the same loop. Weakness: the stiffness depends on the number of rounds. **XPBD** repairs this and is state of the art, also for rigid bodies with many small substeps.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Restitution | Bounciness |
| Effective mass | How easily the contact gives way |
| Sequential impulses, PGS | Solving one after another, in rounds |
| Warm starting | Beginning with the previous solution |
| Baumgarte, slop | Correcting positions softly; tolerance |
| Jacobian | How the constraint changes with the velocities |
| LCP | The exact form of the problem |
| PBD, XPBD | Working with positions |
| Mass ratio | Difficult if large |

## Exercises

1. In the first program, set `rounds` to 1, 8 and 50. Compare cold and warm.
2. Make a cloth out of the rope: a grid with constraints to the right and down.
3. Why must friction be clamped with the *accumulated* normal impulse?

<details><summary>Answers</summary>

3. The impulses of a single round are small corrections and sometimes negative. Only the total corresponds to the real force.

</details>

## Going deeper

- Erin Catto: "Iterative Dynamics with Temporal Coherence" and "Solver2D" (blog, compares all methods).
- Matthias Müller, "Ten Minute Physics": PBD with short programs.
- "Constraints and Solvers", Allen Chou (blog).
