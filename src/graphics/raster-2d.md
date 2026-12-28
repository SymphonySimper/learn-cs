# Drawing lines, circles and curves

The screen knows only pixels, and you want shapes. Turning shapes into pixels is called **rasterising**. In 2D you can see all the ideas that later return in 3D.

## A line

The obvious way is to compute y for each x, and round it. If the line is steep, there are gaps. **Bresenham** (1962) does it with integers only: carry along an error, and take a step to the side when it gets too large.

## A better question

There is a different way of thinking, and it is the one that GPUs use. Do not ask "which pixels do I draw?" but, for *each* pixel, "**am I inside?**"

A **signed distance function** (SDF) says for each point how far it is to the edge: negative inside, positive outside.

```rust
type P = (f32, f32);

fn circle(p: P, c: P, r: f32) -> f32 { (p.0 - c.0).hypot(p.1 - c.1) - r }

/// A thick line with round ends: distance to the nearest point of the segment.
fn segment(p: P, a: P, b: P, r: f32) -> f32 {
    let (ap, ab) = ((p.0 - a.0, p.1 - a.1), (b.0 - a.0, b.1 - a.1));
    let t = ((ap.0 * ab.0 + ap.1 * ab.1) / (ab.0 * ab.0 + ab.1 * ab.1)).clamp(0.0, 1.0);
    (ap.0 - t * ab.0).hypot(ap.1 - t * ab.1) - r
}

fn scene(p: P) -> f32 {
    let ring = circle(p, (12.0, 8.0), 6.0).abs() - 1.0;            // hollow it out
    let handle = segment(p, (17.0, 12.0), (30.0, 14.0), 1.2);
    ring.min(handle)                                                // union
}

fn main() {
    for row in 0..17 {
        let line: String = (0..34).map(|col| {
            let d = scene((col as f32 + 0.5, row as f32 + 0.5));   // the middle of the pixel
            let coverage = (0.5 - d).clamp(0.0, 1.0);              // soft edge, one pixel wide
            b" .:-=+*%#@"[(coverage * 9.0).round() as usize] as char
        }).collect();
        println!("{}", line.trim_end());
    }
}
```

```output

        .+%@@%+.
       =@@@@@@@@=
      =@@*:  :*@@=
     .@@=      =@@.
     +@*        *@+
     %@:        :@%
     @@          @@
     @@          @@
     %@:        :@%
     +@*        *@+
     .@@=      =@@@%*+-:.
      =@@*:  :*@@@@@@@@@@#%+=-.
       =@@@@@@@@=-=+%#@@@@@@@@@.
        .+%@@%+.      .:-+*%@@@.
                             ..
```

Shapes can be combined by arithmetic: union `min(a, b)`, intersection `max(a, b)`, difference `max(a, -b)`, rounding `d - r`, outline `abs(d) - w`. Your user interface with rounded corners and soft shadows is probably drawn like this.

## Aliasing

An edge does not follow the pixel grid. If each pixel is only "in" or "out", you get **steps**. More fundamentally: a pixel is a *sample* of a continuous image. If the image has details finer than the grid, they turn into false patterns: moiré on striped shirts, wheels turning backwards. The sampling theorem in the media part explains why.

The solution is always the same: do not ask for the *point*, but form the **mean over the pixel's area**.

- **Analytical**: calculate the covered area (as above, from the distance).
- **Supersampling** (SSAA): calculate 4 to 64 samples per pixel, and take the average. This looks good and is expensive.
- **MSAA**: only the *edges* several times, the colour once.
- **FXAA, SMAA**: find and soften edges in the finished image. This is cheap, but slightly blurry.
- **TAA**: different sample positions in each frame, averaged over time. Standard in games, with ghosting on fast motion.

## Filling polygons

Is a point inside? Send a ray in any direction and count intersections with the edge.

- **Even–odd**: count the crossings. An odd number means inside.
- **Non-zero**: add 1 or subtract 1 at each crossing, depending on the direction. If the result is not zero, the point is inside. This allows holes on purpose, by direction.

Fast for whole shapes: go line by line, sort intersections, fill between them (**scanline**).

## Curves

A **Bézier curve** has control points. **De Casteljau**: connect them, take the same fraction on each line, connect again, until one point is left.

```rust
type P = (f32, f32);
fn mix(a: P, b: P, t: f32) -> P { (a.0 + (b.0 - a.0) * t, a.1 + (b.1 - a.1) * t) }

/// Splits the curve in the middle until the pieces are nearly straight.
fn flatten(p: [P; 4], tolerance: f32, out: &mut Vec<P>) {
    let off = |q: P| {                                           // distance from the line p0-p3
        let (dx, dy) = (p[3].0 - p[0].0, p[3].1 - p[0].1);
        ((q.0 - p[0].0) * dy - (q.1 - p[0].1) * dx).abs() / dx.hypot(dy).max(1e-6)
    };
    if off(p[1]).max(off(p[2])) < tolerance { out.push(p[3]); return; }
    let (a, b, c) = (mix(p[0], p[1], 0.5), mix(p[1], p[2], 0.5), mix(p[2], p[3], 0.5));
    let (d, e) = (mix(a, b, 0.5), mix(b, c, 0.5));
    let m = mix(d, e, 0.5);                                      // a point on the curve
    flatten([p[0], a, d, m], tolerance, out);
    flatten([m, e, c, p[3]], tolerance, out);
}

fn main() {
    let curve = [(0.0, 0.0), (0.0, 100.0), (100.0, 100.0), (100.0, 0.0)];
    for tolerance in [10.0, 1.0, 0.1] {
        let mut points = vec![curve[0]];
        flatten(curve, tolerance, &mut points);
        let length: f32 = points.windows(2).map(|w| (w[1].0 - w[0].0).hypot(w[1].1 - w[0].1)).sum();
        println!("tolerance {tolerance:>4}: {:>3} pieces, length {length:.2}", points.len() - 1);
    }
}
```

```output
tolerance   10:   4 pieces, length 195.07
tolerance    1:  16 pieces, length 199.69
tolerance  0.1:  32 pieces, length 199.92
```

Few pieces where it is nearly straight, many where it bends. Four points = **cubic**, three = **quadratic**. The curve touches the first and last line, so pieces can be joined smoothly. Fonts, SVG, animation curves (`cubic-bezier`) and car bodies consist of them.

**Splines** join many such pieces. *Catmull–Rom* goes through all points (camera paths). *B-splines* are smoother, but only pass near them. *NURBS* can do exact circles too (CAD).

## Fast copying

**Blit**: copy a rectangle of pixels. For decades, 2D games were nothing else. **Double buffering**: draw in the second buffer, then swap, so that nobody sees half-finished things. If you swap while the screen is being refreshed, there is a visible crack (**tearing**). **VSync** waits.

**Dirty rectangles**: only draw what has changed. Saves power in user interfaces.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Rasterisation | Shape → pixels |
| SDF | Signed distance to the edge |
| Aliasing, anti-aliasing | False patterns by sampling; avoiding them |
| Coverage | Covered share of the pixel |
| Bézier, control point, spline | Curve, its handles, several in a row |
| Tessellation, flattening | Dividing into straight pieces |
| Winding number | How often the edge goes round the point |
| Blit, sprite | Copy a rectangle; a small picture |
| Tearing, VSync | Crack in the picture; waiting for the screen |

## Exercises

1. Cut a bite out of the ring in the example.
2. Write Bresenham for all directions.
3. Draw a rounded rectangle as an SDF. (Tip: use symmetry, `abs`.)

<details><summary>Answers</summary>

1. `ring.max(-circle(p, (12.0, 2.0), 3.0)).min(handle)`.
3. `let q = (p.0.abs() - w + r, p.1.abs() - h + r); q.0.max(0.0).hypot(q.1.max(0.0)) + q.0.max(q.1).min(0.0) - r`.

</details>

## Going deeper

- iquilezles.org: Inigo Quilez's collection of 2D and 3D distance functions.
- "A Primer on Bézier Curves", Pomax (website).
- "The Beauty of Bézier Curves", Freya Holmér (video).
