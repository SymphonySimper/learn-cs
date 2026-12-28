# Soft bodies, cloth and fluids

Rigid bodies are the exception in the world. Flags, jelly, smoke and water have infinitely many degrees of freedom. The common idea: divide it into many small pieces that only talk to their neighbours.

## Cloth

A grid of points with constraints: neighbours (stretching), diagonals (shearing), next but one (bending). With XPBD from the constraints chapter, that is 50 lines. The hard part is *self-collision*: cloth that gets through itself never comes out again.

## Soft bodies

- **Mass–spring nets**: simple, but the behaviour depends on the grid.
- **Finite elements** (FEM): divide into tetrahedra, calculate stretch → tension (stress) → force for each. Real material constants. Engineering uses it for bridges and crash tests.
- **Shape matching**: find the best rigid motion to the rest shape and pull the points towards it. Robust, not very physical, great for games.

## Fluids: two views

**Eulerian**: a fixed grid. "What flows through here?" (Weather station.)
**Lagrangian**: particles move along with the flow. It is like sitting in a balloon and asking "where am I being carried?"

The laws are the **Navier–Stokes equations**: Newton for fluids.

\\[ \frac{\partial u}{\partial t} = \underbrace{-(u \cdot \nabla)u}\_{\text{carried along}} \\; \underbrace{- \frac{1}{\rho}\nabla p}\_{\text{pressure}} \\; \underbrace{+ \nu \nabla^2 u}\_{\text{viscosity}} \\; + g, \qquad \nabla \cdot u = 0 \\]

The last part says: as much flows in as out. Water cannot be compressed.

(Whether smooth solutions always exist in 3D is one of the seven Millennium Problems. We calculate anyway.)

## Smoke on a grid

Jos Stam's **Stable Fluids** (1999) in three steps:

1. **Forces**: smoke rises.
2. **Advection**: what flows into this cell? Go *backwards* along the velocity and interpolate there. Always stable, because no value can exceed the old ones.
3. **Projection**: find a pressure that removes all sources and sinks. A large linear system, solved by Gauss–Seidel (or multigrid).

```rust
const W: usize = 34;
const H: usize = 24;
type Grid = Vec<f32>;
fn at(x: usize, y: usize) -> usize { y * W + x }

/// Where did the fluid in this cell come from? Take the value from there.
fn advect(f: &Grid, u: &Grid, v: &Grid, dt: f32) -> Grid {
    let mut out = vec![0.0; W * H];
    for y in 1..H - 1 { for x in 1..W - 1 {
        let px = (x as f32 - dt * u[at(x, y)]).clamp(0.5, W as f32 - 1.5);
        let py = (y as f32 - dt * v[at(x, y)]).clamp(0.5, H as f32 - 1.5);
        let (i, j) = (px as usize, py as usize);
        let (a, b) = (px - i as f32, py - j as f32);
        out[at(x, y)] = (1.0 - b) * ((1.0 - a) * f[at(i, j)] + a * f[at(i + 1, j)])
                      + b * ((1.0 - a) * f[at(i, j + 1)] + a * f[at(i + 1, j + 1)]);
    } }
    out
}

/// Makes the flow free of sources and sinks. Returns the worst remaining divergence.
fn project(u: &mut Grid, v: &mut Grid) -> f32 {
    let div = |u: &Grid, v: &Grid, x, y| 0.5 * (u[at(x + 1, y)] - u[at(x - 1, y)] + v[at(x, y + 1)] - v[at(x, y - 1)]);
    let mut p = vec![0.0; W * H];
    for _ in 0..80 {
        for y in 1..H - 1 { for x in 1..W - 1 {
            p[at(x, y)] = (p[at(x + 1, y)] + p[at(x - 1, y)] + p[at(x, y + 1)] + p[at(x, y - 1)] - div(u, v, x, y)) / 4.0;
        } }
        for x in 0..W { p[at(x, 0)] = p[at(x, 1)]; p[at(x, H - 1)] = p[at(x, H - 2)]; }
        for y in 0..H { p[at(0, y)] = p[at(1, y)]; p[at(W - 1, y)] = p[at(W - 2, y)]; }
    }
    for y in 1..H - 1 { for x in 1..W - 1 {
        u[at(x, y)] -= 0.5 * (p[at(x + 1, y)] - p[at(x - 1, y)]);
        v[at(x, y)] -= 0.5 * (p[at(x, y + 1)] - p[at(x, y - 1)]);
    } }
    (3..H - 3).flat_map(|y| (3..W - 3).map(move |x| (x, y))).map(|(x, y)| div(u, v, x, y).abs()).fold(0.0, f32::max)
}

fn main() {
    let (mut u, mut v, mut smoke) = (vec![0.0; W * H], vec![0.0; W * H], vec![0.0; W * H]);
    let mut worst = 0.0;
    for step in 0..90 {
        for x in 15..19 { smoke[at(x, 2)] = 1.0; }                                   // the source
        for i in 0..W * H { v[i] += 0.25 * smoke[i]; }                               // it rises
        for y in 5..8 { u[at(14, y)] += 0.08 * (step as f32 * 0.25).sin(); }         // a draught
        worst = project(&mut u, &mut v);
        (u, v, smoke) = (advect(&u, &u, &v, 0.5), advect(&v, &u, &v, 0.5), advect(&smoke, &u, &v, 0.5));
    }
    for y in (0..H).rev() {
        println!("{}", (0..W).map(|x| b" .:-=+*#%@"[(smoke[at(x, y)] * 9.9).min(9.0) as usize] as char)
                       .collect::<String>().trim_end());
    }
    println!("largest divergence {worst:.2}");
}
```

```output

     .--::::::-=*=-::::::-:.
     .--:::...:-*-:...:::-:.
     .:--::..  :#:....:::-:.
     .:---:..  .#.  ..::-::.
     .::--:..  .#.  ..::::.
      .::::.    #.   .....
       .....   .*.     .
               .*.
               .*:
               .*:
               .*:
               .*-
               .*-
               .*=
               .*+.
               .#+.
               :#*.
               :%*:
               -%#:
               +@%=
               +**+


largest divergence 0.11
```

Weakness: the interpolation smooths out fine swirls. **Vorticity confinement** gives them artificially more strength. Better advection methods (MacCormack, FLIP) lose less.

## Water as particles: SPH

**Smoothed-particle hydrodynamics.** Each particle has mass. The density at a place is a weighted sum over the neighbours. If the density is too high, there is pressure, and the particles push each other apart. Splashes come by themselves, and a surface has to be built around the points afterwards (marching cubes).

Two thirds of the time is neighbour search: the spatial grid. **PBF** treats "density = rest density" as a constraint in PBD, and is the usual choice for games.

## The best of both: FLIP and MPM

**FLIP**: particles carry the velocity, and a grid calculates the pressure. The velocities are transferred to the grid, the pressure is solved there, and the result goes back to the particles. Film water is made that way.

**MPM** (material point method): the same for everything that both flows and holds: snow, sand, mud. Known from Disney's *Frozen*.

## Shortcuts for games

- **Height field**: water as a height per column, with waves by \\( a = c^2 \nabla^2 h \\). 10 lines, very effective for ponds.
- **Ocean**: sum of many waves with a realistic distribution, through FFT.
- **Shallow water** for floods.
- **Particles with noise** for smoke: no simulation, good to look at.

## Lattice Boltzmann

A very different idea: in each cell, amounts that fly in 9 directions; at each step, move on and mix. In the limit, Navier–Stokes comes out. Extremely good on GPUs. (A relative of the cellular automata from the theory part.)

## Jargon you can now read

| Term | Meaning |
|---|---|
| Eulerian / Lagrangian | Fixed grid / moving along |
| Advection | Being carried along |
| Divergence-free, projection | No sources; making it so |
| Viscosity | Internal friction: honey |
| Poisson equation | The system for the pressure |
| CFL condition | At most about one cell per step |
| SPH, PBF, FLIP, MPM | Particle methods; mixed methods |
| FEM, stress, strain | Finite elements; tension; stretch |
| CFD | Computational fluid dynamics |

## Exercises

1. Leave out the projection. What does the smoke do?
2. Write the height-field water: `v += c * (mean of neighbours − h); h += v`.
3. Why must `advect` go backwards and not forwards?

<details><summary>Answers</summary>

1. It shoots straight up, without swirls. They arise only because air has to make room.
3. Forwards, the values would land between cells, some cells would get several and some none.

</details>

## Going deeper

- *Fluid Simulation for Computer Graphics*, Robert Bridson.
- "Real-Time Fluid Dynamics for Games", Jos Stam: 100 lines of C.
- Matthias Müller, "Ten Minute Physics", episodes 14–18.
