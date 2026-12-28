# Collision detection

Do these two things touch? And if so: where, in which direction, how deep? This is usually the most expensive part of an engine, and the one with the most geometry.

## Two phases

1000 bodies are half a million pairs. But hardly any of them touch.

**Broad phase**: quickly find pairs that *might* touch, with simple boxes (**AABB**, axis-aligned bounding box).
**Narrow phase**: for the few pairs that are left, calculate exactly.

## Broad phase

Two boxes overlap if they overlap on *each* axis: `a.min <= b.max && b.min <= a.max`.

- **Sort and sweep**: sort all by their left edge, and only compare neighbours that overlap. Between two frames hardly anything changes, so *insertion sort* is nearly free (algorithms part!).
- **Grid** (spatial hash): for things of similar size.
- **Dynamic BVH**: a tree of slightly enlarged boxes; only changed if something leaves its box. Box2D, Bullet and Rapier work this way.

## Narrow phase: SAT

**Separating axis theorem**: two *convex* shapes do not touch exactly if there is a line between them. For polygons, it suffices to test the directions of all edge normals.

For each such direction: cast the "shadow" of both shapes. If there is a gap: done, no contact. If there is a gap in no direction, they overlap, and the direction with the *smallest* overlap is the way out.

```rust
type V = (f64, f64);
fn dot(a: V, b: V) -> f64 { a.0 * b.0 + a.1 * b.1 }

fn crate_at(x: f64, y: f64, half: f64, degrees: f64) -> Vec<V> {
    let (s, c) = degrees.to_radians().sin_cos();
    [(-half, -half), (half, -half), (half, half), (-half, half)]
        .map(|(u, v)| (x + c * u - s * v, y + s * u + c * v)).to_vec()
}

/// None: apart. Otherwise the shortest way to push b out of a.
fn overlap(a: &[V], b: &[V]) -> Option<(V, f64)> {
    let mut best: Option<(V, f64)> = None;
    for shape in [a, b] {
        for i in 0..shape.len() {
            let (p, q) = (shape[i], shape[(i + 1) % shape.len()]);
            let length = (q.0 - p.0).hypot(q.1 - p.1);
            let mut n = ((q.1 - p.1) / length, (p.0 - q.0) / length);     // outward normal
            let range = |s: &[V], n: V| s.iter().map(|&v| dot(v, n))
                .fold((f64::MAX, f64::MIN), |(lo, hi), d| (lo.min(d), hi.max(d)));
            let (ra, rb) = (range(a, n), range(b, n));
            let depth = (ra.1 - rb.0).min(rb.1 - ra.0);
            if depth <= 0.0 { return None; }                               // a gap: finished
            if rb.0 + rb.1 < ra.0 + ra.1 { n = (-n.0, -n.1); }             // from a towards b
            if best.is_none_or(|(_, d)| depth < d) { best = Some((n, depth)); }
        }
    }
    best
}

fn main() {
    let ground = crate_at(0.0, 0.0, 1.0, 0.0);
    for (name, other) in [("far away", crate_at(3.0, 0.0, 1.0, 0.0)),
                          ("slightly in from above", crate_at(0.3, 1.9, 1.0, 0.0)),
                          ("on its corner", crate_at(0.0, 2.3, 1.0, 45.0)),
                          ("boxes overlap, shapes do not", crate_at(2.2, 2.2, 1.0, 45.0))] {
        match overlap(&ground, &other) {
            None => println!("{name}: no contact"),
            Some((n, d)) => println!("{name}: push along ({:.2}, {:.2}) by {d:.3}", n.0, n.1),
        }
    }
}
```

```output
far away: no contact
slightly in from above: push along (-0.00, 1.00) by 0.100
on its corner: push along (-0.00, 1.00) by 0.114
boxes overlap, shapes do not: no contact
```

In 3D, the cross products of all pairs of edges have to be tested as well, for two boxes 15 axes altogether.

## GJK: any convex shape

SAT needs normals. What about capsules, cylinders, or a cloud of points? **GJK** (Gilbert, Johnson, Keerthi) needs only one function for each shape: **support(d)**, "which point is furthest in direction d?".

The idea: subtract the shapes from one another, \\( A \ominus B = \\{a - b\\} \\) (**Minkowski difference**). They touch exactly if this set contains the *origin*. You never compute the whole set. You search for the origin with a triangle (3D: tetrahedron), always replacing the corner that is furthest away. After a few steps: found, or it's certain that it is outside. **EPA** then determines the depth.

## Contact points

A direction and depth are not enough. If a crate lies on the floor, it needs contact at *both* lower corners, otherwise it wobbles. Find the edges facing each other, and cut the one off at the ends of the other (**clipping**). Result: a **manifold** of 1–2 points (3D: up to 4). Number them, so that you recognise the same contact in the next frame. That is important for the next chapter.

## Fast things

A bullet at 900 m/s moves 15 m per step. In one frame it is in front of the wall, in the next behind it (**tunnelling**).

- Test a *ray* or a swept sphere instead of a point.
- **CCD**, continuous collision detection: compute the *time* of the first contact, by repeatedly moving forward by the safe distance (**conservative advancement**, the same thought as in raymarching).
- Smaller steps. Thicker walls.

## Non-convex things

Divide into convex pieces (**convex decomposition**). For landscapes: triangle mesh with a BVH, only for static bodies. Characters are almost always a **capsule**: it glides over edges and never gets stuck.

Collision shapes are not the visible shapes. A tree with 50,000 triangles is a cylinder here.

## Queries

Games need more than contacts: **raycast** (what do I hit?), **overlap** (who is within the explosion's radius?), **shape cast** (does the character fit through there?), **sensors/triggers** (report, don't push back), **layers** (players ignore their own bullets).

## Jargon you can now read

| Term | Meaning |
|---|---|
| Broad / narrow phase | Coarse sorting out / exact test |
| AABB, OBB | Upright box; rotated box |
| SAT | Theorem of the separating axis |
| GJK, EPA, support function | General test for convex shapes; depth; furthest point |
| MTV | Shortest way of separating |
| Manifold | Contact points with normal |
| Tunnelling, CCD | Slipping through; the remedy |
| Trigger, sensor | Reports, but does not push |
| Ghost collision | Getting stuck on inner edges between two floor tiles |

## Exercises

1. Write circle–circle and circle–polygon.
2. Why do characters get stuck when running across a floor of single crates?
3. How would you find out which of 10,000 units is under the mouse?

<details><summary>Answers</summary>

1. Circle–circle: distance < sum of the radii, normal = connecting line. Circle–polygon: nearest point on the edge, then like a point against a circle.
2. Because of tiny penetration, the vertical edge of the next crate is taken as the nearest one (ghost collision). Joined-up edges, or a capsule with a rounded lower end.
3. Grid or BVH; ask with a point.

</details>

## Going deeper

- *Real-Time Collision Detection*, Christer Ericson. The standard work.
- "SAT" and "GJK" at dyn4j.org, with pictures.
- Erin Catto's GDC talks (Box2D).
