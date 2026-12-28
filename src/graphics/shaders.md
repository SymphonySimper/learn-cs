# Writing shaders

If you have never written one, begin with [your first shader](shaders-by-hand.md).

A **shader** is a small program that runs for each corner or each pixel. A 4K picture has 8 million pixels; at 60 frames that is half a billion calls per second. This only works because all of them run at the same time and none knows about the others.

## Thinking in pixels

In ordinary programs: "draw a circle at (100, 100)". In a shader, the question is reversed: **"I am the pixel at (x, y). What colour am I?"** You already know this way of thinking from the distance functions.

A complete fragment shader in GLSL, that you can paste into shadertoy.com:

```glsl
void mainImage(out vec4 colour, in vec2 pixel) {
    vec2 p = (2.0 * pixel - iResolution.xy) / iResolution.y;   // centre 0, height -1..1
    float d = length(p) - 0.5 - 0.05 * sin(8.0 * atan(p.y, p.x) + iTime * 3.0);
    vec3 c = mix(vec3(0.1, 0.3, 0.8), vec3(1.0, 0.7, 0.2), smoothstep(0.01, -0.01, d));
    colour = vec4(c * (1.0 - 0.3 * length(p)), 1.0);
}
```

## The tools

- `mix(a, b, t)` blends linearly from a to b.
- `smoothstep(a, b, x)` makes a soft step. `step(a, x)` makes a hard one.
- `fract(x)`: what is behind the decimal point. Makes *repetition*.
- `length, dot, normalize, reflect`.
- `sin`, for everything that swings.
- **Swizzling**: `v.xy`, `v.zyx`, `c.rgb`.

`fract(p * 5.0)` gives 25 small coordinate systems instead of one: a pattern for free. `floor(p * 5.0)` is the number of the cell.

## Noise

Random, but smooth: the raw material for clouds, stone, wood, fire, terrain. **Value noise**: a random number at each grid point, interpolated smoothly in between. **Perlin/simplex**: random *directions* instead of values, looks better.

One layer looks like blobs. So add several, each with twice the frequency and half the strength: **fractal noise** (fBm).

We simulate a shader on the CPU, to be able to test it:

```rust
/// Shaders have no random generator, only functions: the same input, the same "random" value.
fn hash(x: i32, y: i32) -> f32 {
    let mut h = (x as u32).wrapping_mul(374761393) ^ (y as u32).wrapping_mul(668265263);
    h = (h ^ h >> 13).wrapping_mul(1274126177);
    (h ^ h >> 16) as f32 / u32::MAX as f32
}
fn noise(x: f32, y: f32) -> f32 {
    let (ix, iy) = (x.floor(), y.floor());
    let fade = |t: f32| t * t * (3.0 - 2.0 * t);
    let (u, v) = (fade(x - ix), fade(y - iy));
    let at = |dx, dy| hash(ix as i32 + dx, iy as i32 + dy);
    let mix = |a: f32, b: f32, t: f32| a + (b - a) * t;
    mix(mix(at(0, 0), at(1, 0), u), mix(at(0, 1), at(1, 1), u), v)
}
fn fbm(mut x: f32, mut y: f32) -> f32 {
    let (mut sum, mut strength) = (0.0, 0.5);
    for _ in 0..5 { sum += strength * noise(x, y); x *= 2.0; y *= 2.0; strength *= 0.5; }
    sum
}

/// The "fragment shader": height becomes water, sand, meadow, rock, snow.
fn shade(u: f32, v: f32) -> char {
    match fbm(u * 5.0 + 3.0, v * 5.0) {
        h if h < 0.40 => '~', h if h < 0.45 => '.', h if h < 0.55 => '"', h if h < 0.62 => '^', _ => 'A',
    }
}

fn main() {
    let (w, h) = (72, 18);
    for y in 0..h {
        println!("{}", (0..w).map(|x| shade(x as f32 / w as f32, y as f32 / h as f32 / 2.0)).collect::<String>());
    }
}
```

```output
^^""".~~~~~~~~~~~~~~~~~~...~~~~.""^^^AAAAAAAAAAAAAAAA^^"""""".~~~.~~~~~~
""""...~~~~~~~~~~~~~~~~~~..~.....""""^AAAAAAAAAAAAAAA^^^^^^"".~~~~~~~~~~
"""..."...~~~~~~~~~~~..~~~~.....~~"""^AAAAAAAAAAAA^^^^^^^^^^"..~~~....""
.""""""""""..~~~...~~~~~~~~~~~~~~..""^AAAAAAAAAAA^"""^^^^^^^^""".....""^
."""""^^^^^""""""""".~~~~~~~~~~~~~."""^AAAAAAAA^^^"""^A^^AA^^^^""..."""^
...""""""""""""""""""..~~~~~~~~~~~..."^^^^^AA^AA^^^^^^A^AAAAAAA^""""""""
~~~...""^"""""""""""""".~~~~~~~~~~..""^^^""^^^^^^^AA^AAAAAAAAAAA^^"""".~
~~~~~~.""^^^"""""""""""".~~~~~~~~..""^^^^"""""""^^^AAAAAAAAAAAAAAAA^^".~
~~~~~."""^^^^^""""""""".~~~~~~~~~..""^^""""""^""^^^^^AAAAAAAAAAA^^^^""".
...."""^^^""^^^^^^""""".~~~~~~~~~.""."""""^^^^^^^""""^AA^AAAAAAA^"""..""
^^^^^^^^A^^^AAAAA^^^^^""".~~~~~~~.."""""""""""""""""^^^^^"""""".~~~~~~~~
^^AAA^^^A^AAAAAAAAAA^A^^"".~~~~~..."""""""...""...""""""""""".~~~~~~~~~~
AAAAA^^^^^^A^^^^^^^^"""""..~~~~.""........~~~~~~~~..~~~.""""".~~~~~~~~~~
^^^^^^^""^^"""""""""...~~~~~..."""".....~~~~~~~~~~~~~~~~~.."...~~~~~~~~~
^^""^AAAA^"".....~~~~~~~~~.""^""""""....~~~~~~~~~~~~~~~~~~~~~.~.~~~~~~~~
^^"^^^^A^""""....~~~~~~~~~."""""""""....~~~~~~~~~~~~~~~~~~~~~...~.~~~~~~
^^^^^^^^^"""""""""""..~~~~~~~...~~.....~~~~~~~~~~~~~~~~~~......~~~~~~~~~
^^^^""""""""^^^^^^""~~~~~~~~~~~~~~~~~~...~~~~~~~~~~~~~.."""""..~~~~~~~~~
```

**Domain warping**: disturb the coordinates themselves with noise, `fbm(p + fbm(p))`. Marble, smoke and strange planets.

## Raymarching

Whole 3D scenes in a single fragment shader. Send a ray from the camera through the pixel. The distance function says how far away the nearest surface is, so you can safely go *exactly that far*. Repeat until the distance is nearly 0.

```glsl
float scene(vec3 p) {
    float sphere = length(p - vec3(0, 0.5, 0)) - 0.5;
    float ground = p.y;
    return min(sphere, ground);
}
float march(vec3 origin, vec3 dir) {
    float t = 0.0;
    for (int i = 0; i < 100; i++) {
        float d = scene(origin + t * dir);
        if (d < 0.001 || t > 50.0) break;
        t += d;
    }
    return t;
}
vec3 normal(vec3 p) {                       // the gradient points away from the surface
    vec2 e = vec2(0.001, 0);
    return normalize(vec3(scene(p + e.xyy) - scene(p - e.xyy),
                          scene(p + e.yxy) - scene(p - e.yxy),
                          scene(p + e.yyx) - scene(p - e.yyx)));
}
```

`fract` in the coordinates gives infinitely many spheres. A soft minimum melts shapes together. Most of the astonishing works on Shadertoy are made like this.

## What makes shaders slow

GPU cores run in groups in lockstep (32 or 64 at a time).

- **Branches**: if one in the group goes left and one right, *all* do both (**divergence**). An `if` over a uniform is harmless.
- **Texture access** is the most expensive part, as is memory everywhere. Dependent accesses (coordinates from another texture) doubly so.
- `sin`, `pow`, `sqrt` cost more than `+`. A multiplication and an addition are one step.
- Compute in the vertex shader what is smooth anyway, and once on the CPU what is equal for all.
- `discard` switches off early-z.

**Derivatives**: `dFdx(v)` is the difference to the neighbouring pixel. This is why GPUs always compute blocks of 2×2. It serves to choose mipmaps, and for anti-aliasing: `smoothstep(-w, w, d)` with `w = fwidth(d)` is always exactly one pixel soft.

## Compute shaders

Free computing on the GPU: `workgroup_size(8, 8)`, reading and writing of buffers. For particles, blurring, physics, culling, machine learning. Within a group there is shared fast memory and barriers. A **blur** of radius r costs \\( r^2 \\) per pixel; horizontally and then vertically only \\( 2r \\), with the same result (**separable** filter).

## Languages

**GLSL** (OpenGL, Shadertoy), **HLSL** (Direct3D), **WGSL** (WebGPU), **MSL** (Metal). They are nearly the same, with different spelling. **SPIR-V** is the common intermediate form. **Slang** translates into all of them.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Vertex, fragment (pixel), compute shader | For corners, pixels, free |
| Varying, interpolant | Passed on and interpolated |
| Swizzle | Rearranging components |
| fBm, octave | Layered noise; one layer |
| Raymarching, sphere tracing | Going along the ray by the distance |
| Divergence | Group members go different ways |
| Workgroup, dispatch | Group; starting groups |
| ALU-bound, texture-bound | Limited by computing; by memory |
| Post-processing | Effects on the finished picture |

## Exercises

1. On Shadertoy: a chessboard, then a rotating one, then with soft edges.
2. Raymarch: a sphere merging softly with a box.
3. Animate the map above by using `z = time` as a third dimension of the noise.

<details><summary>Answers</summary>

1. `mod(floor(p.x) + floor(p.y), 2.0)`, before it `p *= mat2(c, -s, s, c)`.
2. `float smin(float a, float b, float k) { float h = max(k - abs(a - b), 0.0) / k; return min(a, b) - h * h * k / 4.0; }`

</details>

## Going deeper

- *The Book of Shaders*, Gonzalez Vivo and Lowe: free, interactive. Begin here.
- iquilezles.org, and shadertoy.com for reading others' code.
- "GPU Gems" 1–3: free online.
