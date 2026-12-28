# Motion, forces and integration

A physics engine answers one question, sixty times a second: where is everything, one moment later? This chapter begins with a single point.

## Three quantities

- **Position** \\( x \\)
- **Velocity** \\( v \\): how position changes
- **Acceleration** \\( a \\): how velocity changes

And Newton's second law links them to the world: \\( F = m a \\). If you know the forces, you know the acceleration, and from it follows everything else. In the language of the maths part, it is a **differential equation**: we know how things change, and look for where they go.

## Euler, and his better brother

The computer goes in small steps \\( \Delta t \\). The obvious way (**explicit Euler**):

```text
x += v * dt
v += a * dt
```

Swap the two lines, so that the *new* velocity moves the position (**semi-implicit** or symplectic Euler):

```text
v += a * dt
x += v * dt
```

It looks like a trifle. See what happens to a spring, or a planet, over time:

```rust
fn energy(x: f64, v: f64) -> f64 { 0.5 * v * v + 0.5 * x * x }     // spring with k = m = 1

fn main() {
    let dt = 0.1;
    println!("{:>6} {:>12} {:>14} {:>8} {:>8}", "time", "explicit", "semi-implicit", "Verlet", "RK4");
    let (mut a, mut b, mut c, mut d) = ((1.0, 0.0), (1.0, 0.0), (1.0, 0.0), (1.0, 0.0));
    for step in 0..=1000 {
        if step % 250 == 0 {
            println!("{:>6} {:>12.3} {:>14.3} {:>8.3} {:>8.3}", step as f64 * dt,
                     energy(a.0, a.1), energy(b.0, b.1), energy(c.0, c.1), energy(d.0, d.1));
        }
        a = (a.0 + a.1 * dt, a.1 - a.0 * dt);                       // explicit: old values for both

        b.1 -= b.0 * dt;                                            // semi-implicit
        b.0 += b.1 * dt;

        c.1 -= c.0 * dt / 2.0;                                      // velocity Verlet: half, whole, half
        c.0 += c.1 * dt;
        c.1 -= c.0 * dt / 2.0;

        let f = |(x, v): (f64, f64)| (v, -x);                       // Runge-Kutta 4: four looks ahead
        let at = |k: (f64, f64), h: f64| (d.0 + k.0 * h, d.1 + k.1 * h);
        let k1 = f(d); let k2 = f(at(k1, dt / 2.0)); let k3 = f(at(k2, dt / 2.0)); let k4 = f(at(k3, dt));
        d.0 += dt / 6.0 * (k1.0 + 2.0 * k2.0 + 2.0 * k3.0 + k4.0);
        d.1 += dt / 6.0 * (k1.1 + 2.0 * k2.1 + 2.0 * k3.1 + k4.1);
    }
}
```

```output
  time     explicit  semi-implicit   Verlet      RK4
     0        0.500          0.500    0.500    0.500
    25        6.016          0.506    0.500    0.500
    50       72.386          0.512    0.500    0.500
    75      870.964          0.517    0.500    0.500
   100    10479.578          0.521    0.500    0.500
```

The right energy is 0.5, for ever. The explicit method creates energy out of nothing, and in games things then "explode". The semi-implicit one costs exactly the same and stays stable. So: **games use semi-implicit Euler.** Verlet is even better at conserving. RK4 is very precise for short periods, needs four evaluations, and slowly loses energy; good for trajectories, unusual in engines.

## Stability

Even the good method fails if the step is too large. For a spring with frequency \\( \omega = \sqrt{k/m} \\), \\( \Delta t < 2/\omega \\) must hold. The **stiffer** the spring is, the smaller the step must be. That is why "a very hard spring" is a bad way of keeping things together. **Implicit** methods (compute with the force at the *end* of the step, which requires solving an equation) are always stable, but swallow energy.

## Fixed steps

If `dt` depends on the frame rate, players with a fast computer jump higher. And no error can be repeated. So the physics always runs in the same steps, however many per frame are needed:

```rust
fn main() {
    let (dt, mut accumulator, mut steps) = (1.0 / 60.0, 0.0, 0);
    let (mut previous, mut x, v) = (0.0, 0.0, 3.0);
    for frame_time in [0.016, 0.033, 0.007, 0.050, 0.5] {
        accumulator += f64::min(frame_time, 0.1);            // after a hiccup, do not catch up on everything
        let mut n = 0;
        while accumulator >= dt {
            previous = x;
            x += v * dt;
            accumulator -= dt;
            n += 1;
        }
        steps += n;
        let shown = previous + (x - previous) * accumulator / dt;    // between two states: smooth
        println!("frame of {:>3.0} ms: {n} steps, x={x:.3}, drawn at {shown:.3}", frame_time * 1000.0);
    }
    println!("{steps} steps");
}
```

```output
frame of  16 ms: 0 steps, x=0.000, drawn at 0.000
frame of  33 ms: 2 steps, x=0.100, drawn at 0.097
frame of   7 ms: 1 steps, x=0.150, drawn at 0.118
frame of  50 ms: 3 steps, x=0.300, drawn at 0.268
frame of 500 ms: 6 steps, x=0.600, drawn at 0.568
12 steps
```

Without the upper limit of 0.1, you get the **spiral of death**: physics takes too long, so the next frame needs more steps, which take even longer …

## Usual forces

- **Gravity**: \\( F = mg \\). Mass cancels out: everything falls equally fast. On a large scale, the formula is \\( G m_1 m_2 / r^2 \\).
- **Spring** (Hooke): \\( F = -k(x - x_0) \\). **Damper**: \\( F = -c\\,v \\).
- **Air resistance**: grows with \\( v^2 \\), so there is a terminal velocity. Simple version: `v *= exp(-c * dt)`, and not `v *= 0.99`, as that depends on the step.
- **Friction**: static and sliding, at most \\( \mu \\) × the normal force.

An **impulse** is a sudden change of velocity, \\( J = m \Delta v \\). Impacts are treated like that, since the forces would be huge and tiny in time.

## What is conserved

**Momentum** \\( \sum m v \\) stays the same if nothing acts from outside. So does **angular momentum**. **Energy** stays the same if nothing rubs. These three are your best tests: print them each second, and you find errors that you do not see.

## Jumping in games

Do not guess gravity and jump speed, but calculate them from what the designer wants: height \\( h \\), time to the highest point \\( t \\):

\\[ g = \frac{2h}{t^2}, \qquad v_0 = \frac{2h}{t} \\]

Most platform games use higher gravity when falling than when rising. Not realistic, but it feels right.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Integrator | Method for steps in time |
| Explicit / implicit | With the old / the new state |
| Symplectic | Keeps the energy in bounds |
| Stiff | Requires tiny steps |
| Timestep, substep | Step; subdivision of it |
| Accumulator | Saved time for fixed steps |
| Impulse | Sudden change of momentum |
| Damping | Loss of velocity |

## Exercises

1. A ball is thrown at 10 m/s at 45°. Simulate it, and compare the distance with the formula \\( v^2/g \\).
2. Why does `v *= 0.99` per frame look different at 30 and 60 frames?
3. Simulate sun and earth with Verlet. Does the orbit remain closed over 1000 years?

<details><summary>Answers</summary>

1. 10.19 m. Smaller steps come closer.
2. In one second, 0.99³⁰ = 0.74 against 0.99⁶⁰ = 0.55.

</details>

## Going deeper

- "Fix Your Timestep!", Glenn Fiedler (gafferongames.com). Compulsory reading.
- *The Nature of Code*, Daniel Shiffman. Free online, playful.
- "Integration Basics", also Glenn Fiedler.
