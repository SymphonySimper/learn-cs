# The GPU pipeline

A GPU does the same as your software rasteriser, with thousands of cores. The machine part explained how it is built. Here it is about how to program it: which stations data passes through, and what the strange API is about.

## The stations

```text
vertices -> [vertex shader] -> assemble triangles -> clip, divide by w, cull
         -> rasteriser -> [fragment shader] -> depth test -> blending -> framebuffer
```

Those in brackets are your programs, and the rest is fixed hardware.

- **Vertex shader**: runs once per corner. Its input is position, normal and UV. Output: position in clip space, and whatever is to be interpolated.
- **Rasteriser**: which pixels? Interpolates with correct perspective.
- **Fragment shader**: runs once per covered pixel. Its output is a colour.
- **Early z**: if the depth is already worse, the fragment shader isn't run at all. So draw opaque things from *front to back*.
- **Blending**: mix with what is already there. Order matters.

Additionally: **compute shaders** (free computing without this pipeline), **tessellation** (refining triangles), **mesh shaders** (creating triangles in small groups, the modern replacement for the front half).

## Talking with the GPU

CPU and GPU are two computers. The CPU writes **command lists**, and the GPU works through them *later*, usually one to two frames behind.

A frame, in the form of the modern APIs:

```text
per frame:
  write uniforms (camera, time) into a buffer
  encoder = begin commands
  pass = begin render pass (target: screen image, clear to blue; depth: clear to 1)
    pass.set_pipeline(p)          shaders + all fixed settings
    pass.set_bind_group(0, g)     buffers and textures the shader may see
    pass.set_vertex_buffer(v)
    pass.set_index_buffer(i)
    pass.draw_indexed(count, instances)
  end pass
  submit; present
```

- **Buffer**: memory on the GPU (vertices, indices, data).
- **Texture + sampler**: image and how to read it (filter, repeat).
- **Uniform**: small data, equal for the entire draw call.
- **Pipeline state object**: all settings baked together, checked and compiled once. Creating it is slow (ms!), switching is cheap. Compiling in the middle of the game is the cause of "shader stutter".
- **Bind group / descriptor set**: a table of what is where.

## The APIs

| | |
|---|---|
| **OpenGL** / WebGL | old, simple, the driver guesses much |
| **Vulkan** | all platforms, everything explicit, 1000 lines for one triangle |
| **Direct3D 12**, **Metal** | the same idea from Microsoft, Apple |
| **WebGPU** / `wgpu` | modern and yet manageable; browser and native. **Begin here** |

Why did the new ones become so laborious? The old drivers did a lot in secret (memory, synchronisation), and did it badly, as they didn't know what you intended. Now you say it yourself.

## Synchronisation

The GPU works on several things at the same time. If pass 2 reads a texture that pass 1 writes, somebody has to say so: a **barrier**. Moreover, compressed render targets must be converted into readable form. In Vulkan you do it by hand; in WebGPU, the library does.

**Frames in flight**: while the GPU draws frame 5, the CPU prepares frame 6. So data that changes per frame must exist two or three times, or else you overwrite what is being read.

**Read back** from the GPU to the CPU? Then the CPU waits for everything before (**stall**). Avoid it, or fetch the result two frames later.

## Fast

**1. Few draw calls.** Each costs the CPU 1–50 µs. 10,000 trees one by one = CPU at the limit, GPU bored.

- **Instancing**: the same mesh 10,000 times in *one* call, with a buffer of positions.
- **Batching**: things of the same material together.
- **Indirect drawing**: the GPU decides itself, in a compute shader, what to draw (**GPU-driven**).

**2. Don't draw what isn't seen.** *Frustum culling* skips objects outside the camera's view, by comparing a sphere around each object with the six planes of the view. *Occlusion culling* skips objects that are hidden behind something, such as a wall.

**3. LOD**: simpler models further away. Triangles smaller than a pixel are especially expensive, because the hardware always works in 2×2 blocks. Unreal's **Nanite** chooses the level automatically for groups of 128 triangles, and draws the tiny ones with its own software rasteriser in a compute shader.

**4. Where is the bottleneck?** Reduce the resolution and measure again. If it gets faster, the pixels are the limit (**fill rate**, fragment shader). If nothing changes, the limit is the vertices or the CPU.

```rust
/// Is a bounding sphere visible? Planes are (normal, distance), the normal pointing inwards.
fn visible(planes: &[([f32; 3], f32)], centre: [f32; 3], radius: f32) -> bool {
    planes.iter().all(|(n, d)| n[0] * centre[0] + n[1] * centre[1] + n[2] * centre[2] + d > -radius)
}

fn main() {
    // camera at the origin looking to -z with a field of view of 90 degrees, 100 m far
    let h = std::f32::consts::FRAC_1_SQRT_2;
    let planes = [([h, 0., -h], 0.), ([-h, 0., -h], 0.), ([0., h, -h], 0.), ([0., -h, -h], 0.),
                  ([0., 0., -1.], -0.1), ([0., 0., 1.], 100.)];
    let trees: Vec<[f32; 3]> = (0..10_000)
        .map(|i| [(i % 100) as f32 * 4.0 - 200.0, 0.0, (i / 100) as f32 * 4.0 - 200.0]).collect();
    let seen = trees.iter().filter(|t| visible(&planes, **t, 2.0)).count();
    println!("{seen} of {} trees need drawing", trees.len());
}
```

```output
676 of 10000 trees need drawing
```

## Mobile phones are different

**Tile-based rendering**: the picture is divided into tiles of, say, 32×32 pixels. Each is finished in fast memory on the chip and written out only once. That saves power. Consequence: tell it honestly what has to be loaded and stored at the beginning and end of a pass. An unnecessary "load" costs more than many triangles.

## Finding errors

Often you see only a black screen, and no error message. This is the usual way to find the cause:

1. Switch on the **validation layer**.
2. **RenderDoc**: record a frame, look at every call, every buffer, every intermediate picture. Indispensable.
3. Output values as colours: `return vec4(normal * 0.5 + 0.5, 1.0)`.
4. Simplify: culling off, depth test off, everything red.

Usual suspects: matrix order, y upside down, wrong winding order, near plane, forgotten depth buffer, wrong stride.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Draw call | An order to draw |
| PSO | Baked pipeline settings |
| Uniform, storage buffer, push constant | Small equal data; large; tiny |
| Bindless | Shader addresses resources by number |
| Render target, attachment | What is drawn into |
| Swap chain, present | Images for the screen; showing |
| Instancing, indirect | Many copies; GPU fills in the parameters |
| Overdraw, fill rate | Painting several times; pixels per second |
| TBDR | Tile-based rendering |
| Bubble, stall | Idle; waiting |

## Exercises

1. With `wgpu`, get a triangle onto the screen, then a rotating cube with depth.
2. Why does transparency not work together with the z-buffer in any order?
3. The frame rate doubles if you halve the window. What is the bottleneck?

<details><summary>Answers</summary>

2. A transparent thing in front would write its depth, and what is behind is then discarded. So: first all opaque ones, then the transparent ones from back to front, without writing depth.
3. Pixels: the fragment shader or memory bandwidth.

</details>

## Going deeper

- "Learn wgpu" (sotrh) and "WebGPU Fundamentals". For OpenGL: learnopengl.com.
- "A trip through the Graphics Pipeline 2011", Fabian Giesen.
- "Render Hell", Simon Trümpler: with animations.
