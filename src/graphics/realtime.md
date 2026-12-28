# Shadows and real-time tricks

The rendering equation demands an infinite sum. You have 16 milliseconds. Real-time graphics is the art of cheating so that nobody notices. Here are the most important tricks.

## Shadow maps

What does the light *not* see? That is in shadow. So:

1. Draw the scene from the **light's viewpoint**, only the depth.
2. When drawing normally: transform each point into the light's view, and compare. Further away than the stored depth? Shadow.

Simple, and full of pitfalls:

- **Shadow acne**: stripes everywhere, because the surface shadows itself owing to limited precision. A small **bias** helps.
- **Peter Panning**: too much bias, and things float.
- **Jagged edges**: average several comparisons (**PCF**).
- **Resolution**: a map for the entire world is too coarse. **Cascades**: one fine map close by, coarser ones further away.
- Real shadows get softer with distance from the object (**PCSS**).

```rust
/// A 2D world seen from the side, with light at a slant. The map stores one depth per ray.
fn main() {
    let height = |x: f32| match x { x if (14.0..18.0).contains(&x) => 6.0, x if (34.0..36.0).contains(&x) => 3.0, _ => 0.0f32 };
    let slope = 1.5;                                       // the light goes 1.5 right per 1 down
    let ray = |x: f32, y: f32| x + slope * y;              // which light ray passes here?
    let depth = |x: f32, y: f32| slope * x - y;            // how far along that ray?
    for (resolution, bias) in [(1.3, 0.0), (1.3, 9.0), (0.2, 0.4)] {
        let mut map = vec![f32::MAX; 400];                 // nearest point on each ray
        for i in 0..1000 {
            let x = i as f32 * 0.05;
            for step in 0..=(height(x) * 20.0) as i32 {
                let y = step as f32 / 20.0;
                let cell = &mut map[(ray(x, y) / resolution) as usize];
                *cell = cell.min(depth(x, y));
            }
        }
        let floor: String = (0..50).map(|x| {
            let (x, y) = (x as f32 + 0.5, height(x as f32 + 0.5));
            let blocker = map[(ray(x, y) / resolution) as usize];
            if y > 0.0 { 'M' } else if depth(x, y) > blocker + bias { '#' } else { '.' }
        }).collect();
        println!("cell {resolution:<4} bias {bias:<3} {floor}");
    }
}
```

```output
cell 1.3  bias 0   ######.#######MMMM##############.#MM#########.####
cell 1.3  bias 9   ..............MMMM#########.......MM..####........
cell 0.2  bias 0.4 ..............MMMM#########.......MM#####.........
```

## Many lights: deferred shading

Normally (**forward**): for each object, all lights. 1000 objects × 100 lights, and much of it gets painted over later.

**Deferred**: first draw only properties into several textures (position, normal, colour, roughness: the **G-buffer**). Then calculate the light only once per *visible* pixel. Costs no longer depend on the number of objects. Disadvantages: much memory bandwidth, transparency has to be handled separately, no MSAA.

**Clustered forward** (Forward+): divide the visible space into small blocks, and list for each the lights that reach it. Then draw normally, with just these. This method is popular today.

## Ambient occlusion

Corners and folds are darker, since less light gets there. **SSAO** looks into the depth buffer: how much of the surroundings of this pixel is in front? Then the result is blurred. Physically dubious, a huge effect: things stand firmly on the ground.

## Reflections

- **Cube map**: a panorama taken from one point. It is cheap, but not exact.
- **Planar**: draw the scene again, mirrored. This works for one mirror or one lake.
- **SSR**, screen-space: follow the ray through the depth buffer. Good, but what is not in the picture can't be mirrored. Notice how reflections vanish at the edge of the screen.
- **Ray tracing**: gives the right picture, and is expensive.

## In time: TAA

A new sample position in each frame, and 90% of the previous picture kept. After ten frames you have ten samples. This requires knowing where each pixel *was* before (**motion vectors**). Where nothing fits (something was hidden before), discard the history, otherwise there is **ghosting**.

The same idea carries almost everything modern: compute only a small, noisy part per frame, and accumulate over time.

**Upscaling** (DLSS, FSR, XeSS): draw at half the resolution and let a neural network or clever filter enlarge it, with the help of earlier frames. **Frame generation** invents entire pictures in between. It looks smoother but doesn't react faster.

## Real-time ray tracing

Since 2018, GPUs have had units that test rays against triangles: billions per second. That is one to two rays per pixel. Far too few, so the picture is terribly noisy. A **denoiser** (over time, space, or by a network) makes something of it. Usually mixed: rasterise the visible, and use rays for shadows, reflections, indirect light. **ReSTIR** reuses good samples of neighbours.

## Post-processing

On the finished picture: bloom, depth of field, motion blur, tone mapping, colour grading, sharpening, film grain, vignette. Each of these is one more pass over the full screen.

## A frame of a modern game

```text
 1 ms  culling on the GPU
 2 ms  shadow maps (4 cascades + a few lamps)
 3 ms  G-buffer
 1 ms  SSAO
 4 ms  light, partly by ray tracing + denoising
 1 ms  transparent things, particles, volumes
 2 ms  TAA / upscaling
 1 ms  post-processing, interface
```

Each number is negotiated: a **budget**. Anyone who wants more must take it from someone else. Open a frame of a game in RenderDoc, or read "frame breakdowns". You will recognise everything.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Shadow map, bias, PCF, CSM | Depth from the light; offset; softening; cascades |
| G-buffer, deferred | Properties first, then light |
| SSAO, SSR | Shading and mirroring from the depth buffer |
| TAA, ghosting, motion vector | Averaging over time; trails; movement per pixel |
| Upscaling, frame generation | Enlarging; inventing |
| Denoiser | Removes noise |
| Lightmap, light probe | Baked light; for moving things |
| Render graph | Plan of all passes and their dependencies |
| Depth prepass | Draw the depth first, to avoid overdraw |

## Exercises

1. In the output, explain the difference between lines 1 and 2, and between 2 and 3.
2. Which technique do you see, if in a game reflections in a puddle vanish as soon as you look down?
3. Forward or deferred: (a) phone game with 2 lights, (b) city at night with 500 lamps?

<details><summary>Answers</summary>

1. Line 1: without bias, the ground shadows itself almost everywhere: acne. Line 2: the large bias removes that, but now the shadow of the small wall no longer touches it: Peter Panning. Line 3: finer cells need only a small bias, and both problems are gone.
2. SSR: what is mirrored is no longer in the picture.
3. (a) Forward. (b) Deferred or clustered.

</details>

## Going deeper

- *Real-Time Rendering*, Akenine-Möller et al.: the reference work.
- Adrian Courrèges' graphics studies (GTA V, DOOM).
- learnopengl.com, "Advanced Lighting"; SIGGRAPH "Advances in Real-Time Rendering" (free slides).
