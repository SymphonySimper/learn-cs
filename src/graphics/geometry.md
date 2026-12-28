# Geometry, curves and computational geometry

How do you store a shape? How do you find the hull around a cloud of points, or the nearest shop? **Computational geometry** answers such questions with algorithms. It is behind maps, robots, CAD, 3D printing and games.

## Describing shapes

| | For | Weakness |
|---|---|---|
| **Triangle mesh** | GPUs, games | only approximates curves |
| **Parametric** (NURBS) | CAD, exact | joining is difficult |
| **Implicit** (SDF) | combining, melting | must be converted for GPUs |
| **Voxels** | medicine, Minecraft | memory grows with the cube |
| **Point cloud** | laser scanners | no surface |
| **Subdivision surface** | characters in films | |
| **Gaussian splats, NeRF** | from photos | hard to edit |

**Constructive solid geometry** (CSG): cube minus cylinder. Trivial with SDFs, notoriously hard with meshes.

## Meshes

Two arrays: points, and triples of indices. For questions such as "which faces adjoin this edge?", you need neighbourhood, for example a **half-edge** structure: each edge is split into two directed ones that know each other, the next, and their face.

**Euler's formula** for closed bodies without holes: \\( V - E + F = 2 \\). This is a good test of whether a mesh is intact. A torus gives 0.

**Manifold**: each edge belongs to exactly two faces. Only then does "inside" make sense. 3D printers insist on it.

What you do with meshes: **simplify** (remove the edge that causes the smallest error: *quadric error metrics*), **smooth**, **subdivide** (Catmull–Clark, Loop: coarse net → soft surface), **unwrap** into UV coordinates.

**Marching cubes**: from an SDF or a CT scan to a mesh. For each cell of a grid: which of the 8 corners are inside? 256 cases, each with a ready table of triangles.

## Convex hull

Put a rubber band around nails in a board. **Andrew's algorithm**: sort by x, and walk along the lower and the upper side. As long as the last three points do not make a left turn, remove the middle one.

```rust
type P = (i32, i32);
/// > 0: left turn, < 0: right turn, 0: straight. Exact, because whole numbers.
fn turn(a: P, b: P, c: P) -> i64 {
    (b.0 - a.0) as i64 * (c.1 - a.1) as i64 - (b.1 - a.1) as i64 * (c.0 - a.0) as i64
}
fn hull(mut pts: Vec<P>) -> Vec<P> {
    pts.sort();
    let half = |points: &mut dyn Iterator<Item = &P>| {
        let mut h: Vec<P> = vec![];
        for &p in points {
            while h.len() >= 2 && turn(h[h.len() - 2], h[h.len() - 1], p) <= 0 { h.pop(); }
            h.push(p);
        }
        h.pop();                                                // it starts the other half
        h
    };
    let (lower, upper) = (half(&mut pts.iter()), half(&mut pts.iter().rev()));
    [lower, upper].concat()
}

fn main() {
    let mut seed = 3u32;
    let mut random = |n: u32| { seed = seed.wrapping_mul(1103515245).wrapping_add(12345); ((seed >> 16) % n) as i32 };
    let points: Vec<P> = (0..22).map(|_| (random(40), random(11))).collect();
    let border = hull(points.clone());
    for y in (0..11).rev() {
        println!("{}", (0..40).map(|x| if border.contains(&(x, y)) { '#' }
                                       else if points.contains(&(x, y)) { 'o' } else { '.' }).collect::<String>());
    }
    let area2: i64 = (0..border.len()).map(|i| {
        let (a, b) = (border[i], border[(i + 1) % border.len()]);
        a.0 as i64 * b.1 as i64 - b.0 as i64 * a.1 as i64         // shoelace formula
    }).sum();
    println!("{} corners, area {}", border.len(), area2 as f64 / 2.0);
}
```

```output
.............#.......#..................
...#...........o........................
....o.......................o...........
........................................
.....o.......o.....oo.............o.o#..
...o....................................
....................o...................
...................o.o..................
#..................o....................
...................................#....
.............#................#.........
8 corners, area 297
```

It takes \\( O(n \log n) \\), because of the sorting. This function `turn` is the atom of almost all planar geometry: is a point left of a line? Do two segments cross? Which way round does a polygon run?

## Robustness

With floating-point numbers, `turn` can give the wrong *sign* for nearly straight points. Then A is left of B, B left of C, and C left of A, and the algorithm crashes or loops for ever. Solutions: whole numbers (snap to a grid), or **exact predicates** (Shewchuk: calculate fast, and only recompute precisely if the result is close to 0). "Just add an epsilon" only moves the problem.

## Triangulating

**Ear clipping** for a simple polygon: find a corner whose triangle contains no other point, cut it off, repeat.

**Delaunay triangulation** for points: no other point is in the circumcircle of any triangle. This avoids thin splinters. It is used for terrain and simulation.

**Voronoi diagram**: for each point, the area that is closest to it. It is the *dual* of Delaunay: connect the points of neighbouring cells. "Which shop is closest?", mobile phone cells, giraffe patterns.

## Searching in space

"What is near here?" without looking at everything:

- **Uniform grid**: with things of roughly equal size, unbeatable. A hash table maps each cell to the list of things in it.
- **Quadtree / octree**: divide into 4 or 8, only where there is much.
- **k-d tree**: divide alternately by x and y. Nearest neighbours in few dimensions. (From about 20 it is no better than trying everything: the **curse of dimensionality**.)
- **BVH**, **R-tree**: boxes around groups.

## More tools

- **Sweep line**: move a line across the plane and only deal with events. All crossings of \\( n \\) segments in \\( O((n+k)\log n) \\).
- **Rotating calipers**: diameter, smallest surrounding box.
- **Minkowski sum**: grow an obstacle by the shape of the robot. Then the robot is a *point*, and path planning is easier. You will see it again in the collision chapter.
- **ICP**: lay two scans over one another: alternately pair nearest points and find the best rotation.

## Shapes from photos

**Photogrammetry**: find the same points in many pictures, calculate camera positions and depth. **NeRF** (2020): train a network that gives colour and density for each place and direction. **Gaussian splatting** (2023): millions of small coloured blobs, sorted and drawn, optimised so that they produce the photos. It runs in real time and looks astonishingly real.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Mesh, topology | Net of faces; how it is connected |
| Manifold, watertight | Clean surface without holes |
| Half-edge | Structure for neighbourhood |
| Convex | Each connecting line lies inside |
| Delaunay, Voronoi | Good triangles; nearest areas |
| Predicate, robust | Yes/no test; reliable despite rounding |
| Retopology, decimation | New, clean net; simplifying |
| Isosurface, marching cubes | Surface of equal value; method for it |

## Exercises

1. Do two segments cross? Use `turn`.
2. Write "point in a convex polygon" in \\( O(\log n) \\).
3. Why does a cube on the GPU have 24 corners and not 8?

<details><summary>Answers</summary>

1. The ends of the one lie on different sides of the other, and the reverse: four calls. Special case 0: on the line.
2. Binary search for the triangle in the fan from the first corner.
3. Each corner belongs to three faces with different *normals* (and UVs).

</details>

## Going deeper

- *Computational Geometry: Algorithms and Applications*, de Berg et al.
- *Polygon Mesh Processing*, Botsch et al.
- redblobgames.com: grids, hexagons, search, with interactive pictures.
