# Game maths

You know vectors from the maths part and matrices from the graphics part. This chapter is a collection of the small questions that come up in *every* game, each with a short answer.

## Vectors in use

- **Direction to**: `(target - me).normalize()`. Watch out if both are in the same place: division by 0.
- **Distance**: compare *squared* and save the root: `d.length_squared() < r * r`.
- **In front of me?** `dot(forward, to_target) > 0`.
- **In my field of view?** `dot(forward, dir) > cos(half_angle)`. No `acos` needed.
- **Left or right?** Sign of the 2D cross product.
- **Slide along a wall**: `v - n * dot(v, n)`.
- **Bounce**: `v - 2 * n * dot(v, n)`.
- **Diagonal running** must not be faster by \\( \sqrt 2 \\): normalise the input vector.

```rust
type V = (f32, f32);
fn sub(a: V, b: V) -> V { (a.0 - b.0, a.1 - b.1) }
fn dot(a: V, b: V) -> f32 { a.0 * b.0 + a.1 * b.1 }
fn cross(a: V, b: V) -> f32 { a.0 * b.1 - a.1 * b.0 }
fn unit(a: V) -> V { let l = dot(a, a).sqrt(); if l > 1e-6 { (a.0 / l, a.1 / l) } else { (0., 0.) } }

/// Where to aim so that the shot meets a target that keeps moving?
fn lead(shooter: V, target: V, velocity: V, speed: f32) -> Option<V> {
    let d = sub(target, shooter);                         // |d + v t| = speed * t, a quadratic in t
    let (a, b, c) = (dot(velocity, velocity) - speed * speed, 2.0 * dot(d, velocity), dot(d, d));
    let t = if a.abs() < 1e-6 { -c / b } else {
        let root = (b * b - 4.0 * a * c).max(-1.0);
        if root < 0.0 { return None; }
        let (t1, t2) = ((-b - root.sqrt()) / (2.0 * a), (-b + root.sqrt()) / (2.0 * a));
        [t1, t2].into_iter().filter(|t| *t > 0.0).fold(f32::INFINITY, f32::min)
    };
    (t.is_finite() && t > 0.0).then_some((target.0 + velocity.0 * t, target.1 + velocity.1 * t))
}

fn main() {
    let (guard, looks, half_angle) = ((0., 0.), (1., 0.), 45f32.to_radians());
    for (name, p) in [("ahead", (5., 2.)), ("beside", (1., 4.)), ("behind", (-3., 0.))] {
        let to = unit(sub(p, guard));
        println!("{name}: {}, {}", if dot(looks, to) > half_angle.cos() { "seen" } else { "not seen" },
                 if cross(looks, to) > 0.0 { "to the left" } else { "straight or right" });
    }
    println!("aim at {:.2?}", lead((0., 0.), (10., 0.), (0., 3.), 5.0));
    println!("aim at {:.2?}", lead((0., 0.), (10., 0.), (9., 0.), 5.0));
}
```

```output
ahead: seen, to the left
beside: not seen, to the left
behind: not seen, straight or right
aim at Some((10.00, 7.50))
aim at None
```

## Lerp, and its relatives

`lerp(a, b, t) = a + (b - a) * t`. This is the most useful function in game development.

- **Inverse lerp**: `(x - a) / (b - a)` answers "how far along am I?" Both together: **remap**, "health 0–100 → colour red–green".
- **Smooth following**: `x = lerp(x, goal, 0.1)` each frame. Nice, but depends on the frame rate! Right:

\\[ x \leftarrow \text{lerp}\left(x, \text{goal}, \\; 1 - e^{-k \\, \Delta t}\right) \\]

- **Smoothstep**: `t * t * (3 - 2 * t)`.
- **Springs**, if the velocity should not have a kink.

## Angles

The shortest turn from 350° to 10° is +20°, and not −340°:

```rust
fn turn(from: f32, to: f32) -> f32 { (to - from + 540.0).rem_euclid(360.0) - 180.0 }
fn follow(x: f32, goal: f32, k: f32, dt: f32) -> f32 { x + (goal - x) * (1.0 - (-k * dt).exp()) }

fn main() {
    println!("{} {} {}", turn(350.0, 10.0), turn(10.0, 350.0), turn(0.0, 90.0));
    for fps in [30, 144] {
        let (mut wrong, mut right) = (0.0, 0.0);
        for _ in 0..fps / 2 {                                      // half a second
            wrong += (100.0 - wrong) * 0.1;
            right = follow(right, 100.0, 5.0, 1.0 / fps as f32);
        }
        println!("{fps:>3} fps: naive {wrong:.1}, correct {right:.1}");
    }
}
```

```output
20 -20 90
 30 fps: naive 79.4, correct 91.8
144 fps: naive 99.9, correct 91.8
```

`atan2(y, x)` gives the angle of a direction, in all four quadrants. But mostly you do without angles: vectors and dot products are shorter and have no jump at 360°.

## Chance

- **Weighted**: choose a random number up to the sum of the weights, and walk along until it is used up. Often: **alias method**, O(1).
- **Fair chance feels unfair.** At 90%, ten attempts in a row contain a miss in 65% of the cases. Many games therefore cheat *in favour of* the player.
- **Shuffle bag**: instead of rolling dice, draw from a shuffled bag (Tetris: all seven pieces, then shuffle anew). No long droughts.
- **Pseudo-random distribution**: the chance rises with each failure.
- **Seeds**: the same start, the same world. Use *separate* generators for world and effects, or else a spark changes the map.
- **In a circle**: `r = sqrt(random)`, otherwise they gather in the centre.

## Grids and hexagons

Tile of a point: `floor(x / size)`, not `as i32` (which rounds towards 0, so there are two tiles with the number 0). **Hexagons**: three axes with \\( q + r + s = 0 \\), distance = `max(|q|, |r|, |s|)`.

## Curves for progress

Experience for level n: linear is boring, exponential (\\( 1.1^n \\)) gets steep, and quadratic is a usual middle way. A common damage formula is `attack * 100 / (100 + armour)`. It never gets negative, and each point of armour is worth the same. Draw the curves before you play them.

## Large worlds

`f32` has 7 digits. At 10 km from the origin, steps are 1 mm, and at 100 km 8 mm: things tremble. Remedies: keep moving the origin to the player (**floating origin**), positions relative to a sector, or `f64`.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Lerp, slerp, remap | Mixing; on the sphere; range to range |
| Frame-rate independent | Same result at any fps |
| Leading a target | Aiming ahead |
| Easing | Curve of progress |
| Shuffle bag, PRD | Fairer chance |
| Seed | Start value |
| Floating origin | Origin moves along |
| Axial coordinates | Coordinates for hexagons |

## Exercises

1. A turret turns at most 90° per second towards its target. Write it.
2. How do you distribute 5 trees randomly, but with a minimum distance?
3. Compute the chance of at least one drop in 100 attempts at 1%.

<details><summary>Answers</summary>

1. `angle += turn(angle, wanted).clamp(-90.0 * dt, 90.0 * dt)`.
2. **Poisson disc sampling**: try random points, and refuse those that are too close (fast with a grid).
3. 1 − 0.99¹⁰⁰ = 63%. Not 100%!

</details>

## Going deeper

- Freya Holmér's lectures "Math for Game Devs" (free videos).
- redblobgames.com, especially "Hexagonal Grids".
- "Math for Game Programmers" (GDC series).
