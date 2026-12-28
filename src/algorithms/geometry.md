# Geometry and spatial indexes

Which objects are near me? Is this click inside that shape? Do these two paths cross? Maps, games, CAD, robots and printers ask such questions all day.

## One tool: orientation

Going from a to b to c, do you turn left or right? The cross product answers:

\\[ (b_x - a_x)(c_y - a_y) - (b_y - a_y)(c_x - a_x) \\]

If the result is positive, the turn goes left (anticlockwise). If it is negative, the turn goes right. If it is zero, the three points are on one line. The value is also twice the area of the triangle. Most of 2D geometry is built from this.

**Do two segments cross?** a and b must be on different sides of the line cd, and c and d on different sides of ab.

**Is a point inside a polygon?** Send a ray from the point to the right and count the edges it crosses. Odd means inside.

**Convex hull**: the shape a rubber band takes around a set of nails. Sort the points from left to right. Walk along, and as long as the last three points do not turn left, throw out the middle one:

```c
#include <stdio.h>
#include <stdlib.h>

typedef struct { long x, y; } P;
long turn(P a, P b, P c) { return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x); }
int cmp(const void *a, const void *b) {
    const P *p = a, *q = b;
    return p->x != q->x ? (p->x > q->x) - (p->x < q->x) : (p->y > q->y) - (p->y < q->y);
}

int hull(P *p, int n, P *h) {
    int k = 0;
    qsort(p, n, sizeof *p, cmp);
    for (int i = 0; i < n; i++) {                        /* lower side */
        while (k >= 2 && turn(h[k - 2], h[k - 1], p[i]) <= 0) k--;
        h[k++] = p[i];
    }
    for (int i = n - 2, low = k + 1; i >= 0; i--) {      /* upper side */
        while (k >= low && turn(h[k - 2], h[k - 1], p[i]) <= 0) k--;
        h[k++] = p[i];
    }
    return k - 1;
}

int main(void) {
    P p[] = {{0, 0}, {4, 0}, {4, 3}, {0, 3}, {2, 1}, {1, 2}, {3, 2}, {2, 5}}, h[17];
    int n = hull(p, 8, h);
    long twice = 0;
    for (int i = 0; i < n; i++) {
        P a = h[i], b = h[(i + 1) % n];
        twice += a.x * b.y - a.y * b.x;                  /* shoelace formula */
        printf("(%ld,%ld) ", a.x, a.y);
    }
    printf("area %.1f\n", twice / 2.0);
}
```

```output
(0,0) (4,0) (4,3) (2,5) (0,3) area 16.0
```

**Beware of floating point.** If three points lie nearly on a line, rounding can give the wrong sign, and the algorithm may loop or crash. Use integers if you can, or **exact predicates** (Shewchuk), which compute with more precision only when it is close.

## Sweep line

Move a vertical line from left to right over the scene, and stop only at events (the start or end of a segment, a crossing). Keep the things that the line touches now in a balanced tree. This turns "compare all pairs" into O(n log n) for crossings of segments, for unions of rectangles, and for the closest pair.

## Finding neighbours: spatial indexes

With 10,000 objects, testing all pairs means 50 million tests per frame. A spatial index throws out most of them at once.

**Uniform grid.** Divide space into cells and list the objects in each. To find neighbours, look at your own cell and the 8 around it. Extremely simple, and best if objects are of similar size and evenly spread. With a hash table from cell to objects (**spatial hashing**), the world may be endless. Start with this.

**Quadtree, octree.** A square splits into four quarters when it holds too much, and those split again. (In 3D: eight.) It adapts to crowded and empty areas.

**k-d tree.** Split at the median by x, then by y, then by x again. Finds the nearest neighbour in O(log n) in low dimensions. From about 20 dimensions, it is no better than looking at everything: the **curse of dimensionality**. In high dimensions, all points are about equally far apart.

A **BVH** is a bounding volume hierarchy. Group *objects*, not space: each node has a box around its children. A ray that misses the box misses everything in it. Ray tracers and physics engines are built on it.

**R-tree.** A B-tree of rectangles, for databases with maps (PostGIS).

| Structure | Good for |
|---|---|
| Grid, spatial hash | many moving objects of similar size |
| Quadtree, octree | uneven distribution |
| k-d tree | nearest neighbours among fixed points |
| BVH | ray tracing, collisions with varied sizes |
| R-tree | data on disk |

## Putting space in a line

Ordinary databases index one dimension. A **space-filling curve** visits every cell of a grid so that near things usually stay near. For the **Z-order** (Morton) curve, interleave the bits of x and y:

```text
x = 101, y = 011   ->   y2 x2 y1 x1 y0 x0 = 0 1 1 0 1 1
```

**Geohash** is this for longitude and latitude, written as text: places with a long common prefix are close to each other. (Not the other way round: two neighbours can be on different sides of a boundary, so check the neighbouring cells too.) Google's **S2** and Uber's **H3** do it better on a sphere. GPUs store textures in such an order, because nearby pixels then share cache lines.

On the earth, straight-line formulas are wrong. Use the **haversine** formula for distances, and libraries for projections.

## Two more names

**Voronoi diagram**: for a set of points, the region that is nearest to each. Which hospital is closest? Its counterpart is the **Delaunay triangulation**, which connects neighbours into triangles that are as little thin as possible. It is used for terrain and simulations.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Convex | Without dents: any two points can see each other |
| AABB, OBB | Axis-aligned box; box that can be turned |
| Broad phase / narrow phase | Rough elimination / exact test |
| k-NN | The k nearest neighbours |
| BVH, octree, k-d tree | Hierarchies over objects or space |
| Morton, Z-order, Hilbert | Space-filling curves |
| Tessellation | Division into simple shapes, usually triangles |
| Robustness | Being correct despite rounding |

## Exercises

1. When do two axis-aligned boxes overlap? Write the condition.
2. A game has 5000 enemies with a radius of about 1, in a world of 1000 × 1000. How large do you make the cells?
3. Find all restaurants within 2 km, using an ordinary database with an index on latitude.

<details><summary>Answers</summary>

1. `a.min_x <= b.max_x && b.min_x <= a.max_x`, and the same for y. It is easier to think of when they do *not* overlap.
2. About the size of the largest interaction, 2 × radius = 2 or somewhat more. Then only 9 cells need to be checked, with few objects in each.
3. Compute a box that contains the circle, let the index find the latitude range, filter by longitude, and compute the exact distance only for what is left. Rough first, exact later.

</details>

## Going deeper

- *Computational Geometry: Algorithms and Applications*, de Berg and others.
- *Real-Time Collision Detection*, Christer Ericson.
- Red Blob Games, on grids, hexagons and maps.
