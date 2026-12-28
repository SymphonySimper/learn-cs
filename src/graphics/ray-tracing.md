# Ray tracing and path tracing

Rasterising asks: which pixels does this triangle cover? **Ray tracing** asks the reverse: what does this *pixel* see? Send a ray from the eye through the pixel into the scene. Shadows, mirrors, glass and indirect light then come almost by themselves. Films are made like this.

## Intersections

A ray is written as \\( p(t) = o + t\\,d \\) with \\( t > 0 \\).

**Sphere**: insert into \\( |p - c|^2 = r^2 \\) and you get a quadratic equation. No solution: missed. **Triangle**: intersect the plane, then test the barycentric coordinates (Möller–Trumbore).

## From ray to path

1984: at each hit, send further rays: to the light (shadow), mirrored, refracted.

1986, Kajiya's **path tracing**: at each hit go on in *one random* direction, until you reach light or give up. A single path is nearly worthless. The mean over thousands is the exact solution of the rendering equation. That is the **Monte Carlo** method from the probability chapter.

```rust
type V3 = [f32; 3];
fn add(a: V3, b: V3) -> V3 { [a[0] + b[0], a[1] + b[1], a[2] + b[2]] }
fn mul(a: V3, s: f32) -> V3 { a.map(|x| x * s) }
fn dot(a: V3, b: V3) -> f32 { a[0] * b[0] + a[1] * b[1] + a[2] * b[2] }
fn unit(a: V3) -> V3 { mul(a, 1.0 / dot(a, a).sqrt()) }

struct Rng(u32);
impl Rng {
    fn next(&mut self) -> f32 {
        self.0 ^= self.0 << 13; self.0 ^= self.0 >> 17; self.0 ^= self.0 << 5;
        (self.0 >> 8) as f32 / (1u32 << 24) as f32
    }
    fn on_sphere(&mut self) -> V3 {
        loop {
            let v = [0; 3].map(|_| self.next() * 2.0 - 1.0);
            let l = dot(v, v);
            if l > 1e-4 && l <= 1.0 { return unit(v); }
        }
    }
}

struct Sphere { c: V3, r: f32, albedo: f32, glow: f32, mirror: bool }

fn hit<'a>(scene: &'a [Sphere], o: V3, d: V3) -> Option<(f32, &'a Sphere)> {
    scene.iter().filter_map(|s| {
        let oc = add(o, mul(s.c, -1.0));
        let (b, c) = (dot(oc, d), dot(oc, oc) - s.r * s.r);
        let root = b * b - c;
        if root < 0.0 { return None; }
        [-b - root.sqrt(), -b + root.sqrt()].into_iter().find(|&t| t > 1e-3).map(|t| (t, s))
    }).min_by(|a, b| a.0.total_cmp(&b.0))
}

/// One random path; how much light does it bring back?
fn trace(scene: &[Sphere], mut o: V3, mut d: V3, rng: &mut Rng) -> f32 {
    let mut left = 1.0;                                  // how much of the light survives
    for _ in 0..6 {
        let Some((t, s)) = hit(scene, o, d) else { return left * 0.04; };   // dim sky
        if s.glow > 0.0 { return left * s.glow; }
        o = add(o, mul(d, t));
        let n = mul(add(o, mul(s.c, -1.0)), 1.0 / s.r);
        d = if s.mirror { add(d, mul(n, -2.0 * dot(d, n))) }
            else { unit(add(n, mul(rng.on_sphere(), 0.999))) };             // prefers the normal
        left *= s.albedo;
    }
    0.0
}

fn main() {
    let ball = |c, r, albedo, glow, mirror| Sphere { c, r, albedo, glow, mirror };
    let scene = [ball([0., -1000., 0.], 1000., 0.6, 0., false),              // the ground
                 ball([-1.3, 1., 0.], 1., 0.8, 0., false), ball([1.1, 1., -0.3], 1., 0.9, 0., true),
                 ball([-4.5, 6., 2.], 3.0, 0., 5., false)];                  // the lamp
    let (w, h, mut rng) = (66, 24, Rng(1));
    for y in 0..h {
        let line: String = (0..w).map(|x| {
            let mut sum = 0.0;
            for _ in 0..400 {
                let (u, v) = ((x as f32 + rng.next()) / w as f32 - 0.5, 0.5 - (y as f32 + rng.next()) / h as f32);
                sum += trace(&scene, [0., 1.4, 6.], unit([u * 1.0, v * 0.73 - 0.09, -1.0]), &mut rng);
            }
            let c = sum / 400.0;
            b" .:-=+*#%@"[((c / (1.0 + c)).powf(0.45) * 10.5).min(9.0) as usize] as char
        }).collect();
        println!("{}", line.trim_end());
    }
}
```

```output
::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
:::::::::::::::==+=+-=::::::::::::::::::::::::::::::::::::::::::::
:::::::::::+*######****++-::::::::::::::::::::::::::::::::::::::::
:::::::::+###%####*#**+++=-:::::::::::::+=::::::::::::::::::::::::
::::::::*#####**#****+++====-:::::::::%@@@%:::::::::::::::::::::::
:::::::*######*******+++=====-::::::-*@@@@+:::::::::::::::::::::::
:::::::########***++++=====-=-:::::-==##+:::::::::::::::::::::::::
-:::::-*********+++++=========-:-:-===++=====----::-:-:::::::.:..:
--=-=-=*#****+**+++++===-=====----==-=+*+*+++++======---::-:::--::
+=+=++=+****+*++++++=++=========+===:::++++++=+===+=-:-==------=--
+***++**+**+*+++++++======-==++++==+=-==+++++++===--:---==--------
************++++++++=+===--=-=--===-=====+====---::.:.:.:::::-:---
***********++====-=--:-::-:::-:--=======----:::.::.:::::..:::-::--
##****#****+*++====-=-=-=====++==+++++++*+++++++=+==+=============
**#***#*#**********************++*+**+++*+++++++++++++++++++===+++
#***********************+*******+*+**+++*++++++++++++=++=+==++++++
*##*********************+******+*+*+**++++++++++++++++++=+++=+++++
***#***************************++****+****+*++++++++++=++++++++==+
***********************+**+*++++*+*++*+**++++++++++*+++*+++++=++++
*****************+**+*+*+*++*++*****++*+++++++*+++*+*++++++++++++=
```

Soft shadows, a mirror ball, light bouncing from the ground: nobody programmed any of these. They follow from "choose a random direction and see".

(The trick in `n + random point on the sphere`: directions near the normal come more often, just as the factor \\( n \cdot l \\) demands. So this factor disappears from the calculation.)

## Noise, and how to fight it

The error falls with \\( 1/\sqrt{N} \\): for half the noise, four times as many samples. So choose samples *more cleverly*:

- **Importance sampling**: more samples where more light comes from. For each, divide by its probability, so the mean stays right.
- **Next event estimation**: at each hit, ask a light source directly. For small lamps, this brings a factor of a hundred.
- **Multiple importance sampling**: combine both methods (Veach, 1997).
- **Russian roulette**: end weak paths by chance, and count the surviving ones for more.
- **Better random numbers**: evenly spread sequences (Sobol, blue noise) instead of truly random ones.
- **Denoise** the picture at the end.

Clever ways to difficult light (through a glass of water onto the table, **caustics**): *bidirectional* path tracing, *photon mapping*, *Metropolis*.

## BVH: a million triangles

Testing each ray against each triangle doesn't work. Put boxes around groups, boxes around boxes, up to a tree: the **bounding volume hierarchy**. If the ray misses the box, everything within is settled. So a ray needs \\( O(\log n) \\) tests instead of \\( O(n) \\).

How should you divide the triangles into groups? **SAH** (surface area heuristic): the probability that a ray hits a box is proportional to its *surface*. So choose the division that minimises (surface × number) on both sides. Test for a box: compare entry and exit for three pairs of planes (**slab test**), a few instructions.

If something moves, adapt the boxes from below (*refit*), and now and then build the tree anew. GPUs have hardware for traversal.

## Rasterise or trace?

| | Rasterising | Ray tracing |
|---|---|---|
| Loop | for each triangle: pixels | for each pixel: triangles |
| Memory access | orderly | jumps around |
| Primary visibility | very fast | slower |
| Shadows, mirrors, indirect | tricks | natural |

So games mix both.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Primary, shadow, secondary ray | From the eye; to the light; further |
| Path tracing | One random path per sample |
| Bounce | One reflection |
| spp | Samples per pixel |
| Unbiased | Right on average, only noisy |
| Fireflies | Single, far too bright pixels |
| BVH, SAH | Tree of boxes; the building rule |
| NEE, MIS | Asking the light directly; combining |
| Caustics | Focused light |

## Exercises

1. Set 400 samples to 10. What do you see? By what factor does the noise grow?
2. Write the picture in colour, larger, with threads (one row per task: no locks necessary).
3. Add glass (refraction, Fresnel).

<details><summary>Answers</summary>

1. By \\( \sqrt{40} \approx 6 \\).
2. `albedo: V3`. Each thread needs its own `Rng` with a different seed, or else all rows show the same pattern.

</details>

## Going deeper

- "Ray Tracing in One Weekend", Peter Shirley: free, and *the* start. Do it, in Rust.
- *Physically Based Rendering*: pbr-book.org.
- "How to build a BVH", Jacco Bikker (blog series).
