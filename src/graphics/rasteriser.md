# Build a software rasteriser

Three-dimensional graphics from nothing: no GPU, no library, only a `Vec` of pixels. After these 100 lines you will know what a graphics card does, because it does exactly this, only a thousand times in parallel.

## Why triangles?

Three points always lie in one plane. Inside and outside are clear. Values at the corners can be interpolated linearly. And every surface can be approximated with them. So: everything is triangles.

## Inside or outside?

The **edge function** from the maths part (the 2D cross product):

\\[ E(a, b, p) = (b_x - a_x)(p_y - a_y) - (b_y - a_y)(p_x - a_x) \\]

It is positive on one side of the edge and negative on the other, and its size is twice the area of the triangle \\( a, b, p \\). If a point is on the same side of all three edges, it is inside.

And as a gift: the three areas divided by the total are the **barycentric coordinates**, the weights for interpolating between the corners.

## Who is in front?

**Z-buffer**: for each pixel, remember the depth of the nearest thing so far. Only draw if you are nearer. Simple, and any order works.

(The alternative, the *painter's algorithm*: sort from back to front. Fails if three triangles overlap each other in a ring.)

## The program

```rust
type V3 = [f32; 3];
fn sub(a: V3, b: V3) -> V3 { [a[0] - b[0], a[1] - b[1], a[2] - b[2]] }
fn dot(a: V3, b: V3) -> f32 { a[0] * b[0] + a[1] * b[1] + a[2] * b[2] }
fn cross(a: V3, b: V3) -> V3 {
    [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
}
fn unit(a: V3) -> V3 { let l = dot(a, a).sqrt(); a.map(|x| x / l) }

const W: usize = 60;
const H: usize = 28;

struct Canvas { colour: Vec<f32>, depth: Vec<f32> }

impl Canvas {
    /// `p`: x and y in pixels, z the distance from the camera.
    fn triangle(&mut self, p: [V3; 3], shade: [f32; 3]) {
        let edge = |a: V3, b: V3, x: f32, y: f32| (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]);
        let area = edge(p[0], p[1], p[2][0], p[2][1]);
        if area <= 0.0 { return; }                              // back face: cannot be seen
        let bound = |i: usize, max: usize| {                    // only look at the surrounding box
            let lo = p.iter().map(|v| v[i]).fold(f32::MAX, f32::min).floor().max(0.0) as usize;
            let hi = p.iter().map(|v| v[i]).fold(f32::MIN, f32::max).ceil().max(0.0) as usize;
            lo..hi.min(max)
        };
        for y in bound(1, H) { for x in bound(0, W) {
            let (cx, cy) = (x as f32 + 0.5, y as f32 + 0.5);
            let w = [edge(p[1], p[2], cx, cy), edge(p[2], p[0], cx, cy), edge(p[0], p[1], cx, cy)]
                .map(|e| e / area);
            if w.iter().any(|&w| w < 0.0) { continue; }
            // Perspective: 1/z and value/z are linear on the screen, z and value are not.
            let inv_z: f32 = (0..3).map(|i| w[i] / p[i][2]).sum();
            let z = 1.0 / inv_z;
            let at = y * W + x;
            if z < self.depth[at] {
                self.depth[at] = z;
                self.colour[at] = z * (0..3).map(|i| w[i] * shade[i] / p[i][2]).sum::<f32>();
            }
        } }
    }
}

/// A torus as a grid of points with their normals.
fn torus(i: usize, j: usize, n: usize, m: usize) -> (V3, V3) {
    let (u, v) = (i as f32 / n as f32 * std::f32::consts::TAU, j as f32 / m as f32 * std::f32::consts::TAU);
    let normal = [u.cos() * v.cos(), v.sin(), u.sin() * v.cos()];
    let centre = [u.cos(), 0.0, u.sin()];
    (std::array::from_fn(|k| centre[k] + 0.45 * normal[k]), normal)
}

fn main() {
    let mut c = Canvas { colour: vec![0.0; W * H], depth: vec![f32::MAX; W * H] };
    let light = unit([-0.5, 0.8, 0.6]);
    let (s, co) = 0.9f32.sin_cos();                              // tilt around the x axis
    let turn = |v: V3| [v[0], co * v[1] - s * v[2], s * v[1] + co * v[2]];
    // "Vertex shader": from the model to the screen, and the brightness at the corner
    let vertex = |i, j| {
        let (position, normal) = torus(i, j, 40, 20);
        let (p, n) = (turn(position), turn(normal));
        let z = 4.0 - p[2];                                      // camera at z = 4
        let screen = [W as f32 / 2.0 + p[0] / z * 72.0, H as f32 / 2.0 - p[1] / z * 36.0, z];
        (screen, 0.1 + 0.9 * dot(n, light).max(0.0))
    };
    for i in 0..40 { for j in 0..20 {
        let [a, b, d, e] = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)].map(|(i, j)| vertex(i, j));
        for t in [[a, b, d], [a, d, e]] { c.triangle(t.map(|v| v.0), t.map(|v| v.1)); }
    } }
    // which way round is the front? n and the cross product must agree in the model
    let [a, b, d] = [(0, 0), (1, 0), (1, 1)].map(|(i, j)| torus(i, j, 40, 20));
    assert!(dot(cross(sub(b.0, a.0), sub(d.0, a.0)), a.1) < 0.0);
    for row in c.colour.chunks(W) {
        let line: String = row.iter().map(|&v| b" .:-=+*#%@"[(v * 9.0).round() as usize] as char).collect();
        println!("{}", line.trim_end());
    }
}
```

```output




                         %%%%%%%%%#
                  @@%%%%%%%####%%%%%%%%%##
              @@%%%####********######%%%%%%##*
           @@@%%###**+++++++++++***####%%%%%%%##*
         @@@%%##**++==---------==+++**##%%%%%%%%#*+
       @@@%%##**++=--:::.......::-==+**##%%%%%%%%##*=
      @@@%%%#**+=--::.............:-=++*#%%%%@@%%%##*+
     @@@%%%##*++=-:.........    ....:-=*#%%%@@@@%%%#*+=
    %@@@%%%##*++=-:....              .-+*#%@@@@@%%%##*+-
   #%%%%%%%###*+=-:..                  -*%%@@@@@%%%#**+=.
   %%%%%%%%%###*+=-.                    #%@@@@@%%%##*++-:
   #%%%%%%%%%###**+=:                  #%@@@@@%%%##**+=-:
   ##%%%%%%%%%%####**+-              #%@@@@@%%%%##**++=:.
   *##%%%%%%%%%%%%%#######***  ##%%%%%@@@%%%%%###**++=-:.
    *###%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###**++==-:.
    =**######%%%%%%%%%%%%%%%%%%%%%%%%%%%#####**+++=--:..
     =+***#########%#%%%%%%%%%%%%#########***+++=--::..
      -=++****######################*****++++==--::...
        -=++++***********************++++===---::...
          :-==++++++++++++++++++++++=====---:::...
            .:---==================-----:::.....
               ..::-------------::::::.......
                   ......::..............
```

## What happens in it

- **Backface culling** (`area <= 0`): in closed bodies, triangles that face away are never visible. Half of the work saved. (The screen's y points down, so the direction of rotation is reversed. That is what the `assert` is for.)
- **Bounding box**: only test pixels that are possible.
- **Perspective-correct interpolation.** On the screen, the middle of a line is *not* the middle in space: the far half looks shorter. But \\( 1/z \\) and \\( \text{value}/z \\) are linear. The first PlayStation left this out, and its textures wobbled famously.
- **Gouraud shading**: brightness at the corners, then interpolated. If instead you interpolate the *normal* and compute per pixel, you get **Phong shading**: better highlights.

## What is missing

1. **Clipping**: triangles that go through the near plane. Divide by \\( z \approx 0 \\) and everything explodes. They must be cut beforehand (Sutherland–Hodgman).
2. **Fill rule**: if two triangles share an edge, each pixel must belong to exactly *one*. GPUs follow the *top-left rule*.
3. **Textures.** Interpolate coordinates \\( (u, v) \\) and look up in an image. From afar, one pixel covers many texels: flicker. Remedy: **mipmaps**, versions of the texture at half, quarter … size, 33% more memory. *Trilinear* filtering blends between two of these versions. *Anisotropic* filtering looks better on surfaces seen at a slant.
4. **Loading models.** The `.obj` format is text: `v x y z` for corners and `f 1 2 3` for faces. An afternoon's work, and worth it.
5. **Speed.** Several rows at once with threads, 8 pixels at once with SIMD: the edge functions change by a constant amount per pixel.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Vertex, mesh, index buffer | Corner; net of triangles; which corners form one |
| Barycentric | Weights of the three corners |
| Depth buffer | Nearest depth per pixel |
| Culling | Leaving out what is not visible |
| Winding order | Direction of the corners, determines the front |
| Overdraw | A pixel painted several times |
| UV, texel, mipmap | Texture coordinates; pixel of the texture; smaller versions |
| Fragment | Candidate for a pixel |
| Gouraud, Phong shading | Light at the corner; at the pixel |

## Exercises

1. Interpolate the normal instead of the brightness, and add a highlight.
2. Write a picture as PPM instead of text, at 800×600.
3. Turn it a little for each frame and clear the terminal in between: an animation.

## Going deeper

- "tinyrenderer", Dmitry Sokolov: a complete rasteriser with shadows in 500 lines, step by step.
- "Rasterization: a Practical Implementation", scratchapixel.com.
- "Triangle rasterization in practice", Fabian Giesen (blog).
