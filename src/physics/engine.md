# Build a physics engine

All the parts are ready: integration, collision detection, contact solver. Now we put them together into a small but real 2D engine with circles and boxes that stack, tumble and come to rest.

## The loop

```text
for each step:
    1. v += g * dt                             forces
    2. broad phase -> pairs -> narrow phase -> contacts
    3. several rounds: impulses at each contact   (normal + friction)
    4. x += v * dt, angle += spin * dt         movement
    5. push apart what still overlaps
```

The order is important: the solver works on *velocities* before the movement. So wrong movements do not happen at all, instead of being corrected afterwards.

## The code

Circles only, so that it stays readable. The solver is complete, and doesn't care about the shape.

```rust
type V = (f64, f64);
fn add(a: V, b: V, s: f64) -> V { (a.0 + b.0 * s, a.1 + b.1 * s) }
fn dot(a: V, b: V) -> f64 { a.0 * b.0 + a.1 * b.1 }
fn cross(a: V, b: V) -> f64 { a.0 * b.1 - a.1 * b.0 }

#[derive(Clone)]
struct Ball { x: V, v: V, spin: f64, r: f64, inv_m: f64, inv_i: f64 }

struct Contact { a: usize, b: usize, n: V, depth: f64, push: f64, rub: f64 }

struct World { balls: Vec<Ball>, bounce: f64, friction: f64 }

impl World {
    fn add(&mut self, x: V, r: f64, fixed: bool) {
        let m = r * r * std::f64::consts::PI;
        let (inv_m, inv_i) = if fixed { (0.0, 0.0) } else { (1.0 / m, 2.0 / (m * r * r)) };
        self.balls.push(Ball { x, v: (0., 0.), spin: 0., r, inv_m, inv_i });
    }

    fn contacts(&self) -> Vec<Contact> {
        let mut order: Vec<usize> = (0..self.balls.len()).collect();       // sort and sweep
        let left = |i: usize| self.balls[i].x.0 - self.balls[i].r;
        order.sort_by(|&i, &j| left(i).total_cmp(&left(j)));
        let mut out = vec![];
        for (k, &i) in order.iter().enumerate() {
            for &j in &order[k + 1..] {
                let (a, b) = (&self.balls[i], &self.balls[j]);
                if left(j) > a.x.0 + a.r { break; }                        // nobody further can touch
                let d = add(b.x, a.x, -1.0);
                let distance = dot(d, d).sqrt();
                if distance < a.r + b.r && a.inv_m + b.inv_m > 0.0 {
                    let n = (d.0 / distance, d.1 / distance);
                    out.push(Contact { a: i, b: j, n, depth: a.r + b.r - distance, push: 0., rub: 0. });
                }
            }
        }
        out
    }

    /// Velocity of b relative to a, at the contact point.
    fn relative(&self, c: &Contact) -> V {
        let (a, b) = (&self.balls[c.a], &self.balls[c.b]);
        let at = |body: &Ball, r: V| (body.v.0 - body.spin * r.1, body.v.1 + body.spin * r.0);
        add(at(b, (-c.n.0 * b.r, -c.n.1 * b.r)), at(a, (c.n.0 * a.r, c.n.1 * a.r)), -1.0)
    }

    fn impulse(&mut self, c: &Contact, j: V) {
        for (i, sign) in [(c.a, -1.0), (c.b, 1.0)] {
            let b = &mut self.balls[i];
            let r = (-sign * c.n.0 * b.r, -sign * c.n.1 * b.r);
            b.v = add(b.v, j, sign * b.inv_m);
            b.spin += cross(r, j) * sign * b.inv_i;
        }
    }

    fn step(&mut self, dt: f64) {
        for b in self.balls.iter_mut().filter(|b| b.inv_m > 0.0) { b.v.1 -= 10.0 * dt; }
        let mut contacts = self.contacts();
        let goals: Vec<f64> = contacts.iter().map(|c| {
            let vn = dot(self.relative(c), c.n);
            if vn < -0.5 { -self.bounce * vn } else { 0.0 }                // only real impacts bounce
        }).collect();
        for _ in 0..10 {
            for (c, goal) in contacts.iter_mut().zip(&goals) {
                let (a, b) = (&self.balls[c.a], &self.balls[c.b]);
                let inv = a.inv_m + b.inv_m;
                let inv_t = inv + a.r * a.r * a.inv_i + b.r * b.r * b.inv_i;
                // normal: push only
                let j = (goal - dot(self.relative(c), c.n)) / inv;
                let total = (c.push + j).max(0.0);
                self.impulse(c, (c.n.0 * (total - c.push), c.n.1 * (total - c.push)));
                c.push = total;
                // friction: along the surface, limited by the normal impulse
                let t = (-c.n.1, c.n.0);
                let j = -dot(self.relative(c), t) / inv_t;
                let limit = self.friction * c.push;
                let total = (c.rub + j).clamp(-limit, limit);
                self.impulse(c, (t.0 * (total - c.rub), t.1 * (total - c.rub)));
                c.rub = total;
            }
        }
        for b in &mut self.balls { b.x = add(b.x, b.v, dt); }
        for c in &contacts {                                               // position correction
            let (ma, mb) = (self.balls[c.a].inv_m, self.balls[c.b].inv_m);
            let s = 0.3 * (c.depth - 0.01).max(0.0) / (ma + mb);
            self.balls[c.a].x = add(self.balls[c.a].x, c.n, -s * ma);
            self.balls[c.b].x = add(self.balls[c.b].x, c.n, s * mb);
        }
    }

    fn draw(&self) {
        for row in (0..9).rev() {
            let line: String = (0..48).map(|col| {
                let p = (col as f64 / 4.0 - 6.0 + 0.125, row as f64 / 2.0 + 0.25);
                match self.balls.iter().find(|b| { let d = add(p, b.x, -1.0); dot(d, d) < b.r * b.r }) {
                    Some(b) if b.inv_m == 0.0 => '#',
                    Some(_) => 'o',
                    None => ' ',
                }
            }).collect();
            println!("|{line}|");
        }
    }
}

fn main() {
    let mut w = World { balls: vec![], bounce: 0.3, friction: 0.5 };
    w.add((0.0, -1000.0), 1000.0, true);                                   // floor
    w.add((-1004.5, 0.0), 1000.0, true);                                   // walls
    w.add((1004.5, 0.0), 1000.0, true);
    for i in 0..18 { w.add((-1.5 + (i % 4) as f64 + 0.1 * (i % 3) as f64, 3.0 + i as f64), 0.4 + 0.1 * (i % 4) as f64, false); }
    for frame in 0..=600 {
        if frame == 45 || frame == 600 { println!("after {:.2} s", frame as f64 / 60.0); w.draw(); }
        w.step(1.0 / 60.0);
    }
    let fastest = w.balls.iter().map(|b| dot(b.v, b.v).sqrt()).fold(0.0, f64::max);
    let deepest = w.contacts().iter().map(|c| c.depth).fold(0.0, f64::max);
    println!("fastest {fastest:.3} m/s, deepest overlap {:.0} mm", deepest * 1000.0);
}
```

```output
after 0.75 s
|######           ooo                      ######|
|######            o          oo           ######|
|######                     oooooo         ######|
|######                      oooo          ######|
|######                  ooooo             ######|
|######                   oooo             ######|
|######              oooo                  ######|
|######           oo  ooo                  ######|
|######           oo                       ######|
after 10.00 s
|######                                    ######|
|######                                    ######|
|######                   oooo             ######|
|######                  oooooo            ######|
|######  o  ooo           oooo o   ooooo   ######|
|###### ooo ooo  oooo   oooo ooooo ooooo   ######|
|######oooooooooooooo   oooo  oooooooooooo ######|
|###### oo oooooooooooooooooooooooooooooooo######|
|###### ooooooooooooooooooooooo ooooo oooo ######|
fastest 0.064 m/s, deepest overlap 15 mm
```

(A trick: floor and walls are gigantic, immovable circles. So there is only one kind of shape.)

## Testing

You cannot see whether physics is right. So check automatically:

- **Conservation**: without gravity and friction, momentum and (with `bounce = 1`) energy remain the same.
- **Rest**: after 10 s, a pile is quiet, and nothing overlaps by more than a few millimetres.
- **Known answers**: a ball rolls down a slope with \\( \frac23 g \sin\alpha \\) (a disc).
- **Determinism**: two runs are identical, bit by bit. You need that for replays and network play. Between different processors it is hard: `sin` and the order of additions may differ.

## From here on

1. **Boxes and polygons**: SAT + clipping from the collision chapter. The solver stays unchanged, except that `r` is now a real lever.
2. **Warm starting**: a map from (a, b, feature) → old impulses.
3. **Joints**, with the same scheme.
4. **Sleeping** by islands.
5. **Substeps**: instead of 10 rounds, 4 small steps with 1–2 rounds each. Works better for most things ("small steps", 2019).
6. **3D**: quaternions, inertia matrices, 4-point manifolds, friction in two directions.
7. **Threads**: colour the contact graph, so that contacts of the same colour share no body.

## Take one

**Rapier** (Rust, 2D and 3D), **Box2D** (C, 2D), **Jolt** (C++, 3D), PhysX, Bullet, MuJoCo (robots and research). Build your own to understand, and use one of these to ship.

## Jargon you can now read

| Term | Meaning |
|---|---|
| World, body, shape, fixture | Everything; a body; its form; the connection of both |
| Solver iterations, substeps | Rounds; subdivision |
| Determinism | Same input, same result |
| Constraint graph, colouring | For parallel solving |
| Character controller | Special movement for figures |

## Exercises

1. Remove the clamp `max(0.0)`. What happens to the pile, and why?
2. Set `friction` to 0. How does the picture change?
3. Give each ball a colour and show it in a window (`macroquad` needs 20 lines for that).

<details><summary>Answers</summary>

1. Contacts pull as well: balls stick to one another and don't bounce off properly.
2. The pile flows apart, the surface becomes flatter, and balls no longer roll but slide.

</details>

## Going deeper

- Box2D v3 source code: small, clean, well commented.
- *Game Physics Engine Development*, Ian Millington.
- "Small Steps in Physics Simulation", Macklin et al.
