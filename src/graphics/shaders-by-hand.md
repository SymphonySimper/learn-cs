# Your first shader, step by step

A **shader** sounds like magic, and is a small function that answers one question: **"I'm the pixel at this place. What colour am I?"** The graphics card asks every pixel at the same time. This chapter builds up a picture in five small steps. The [next one](shaders.md) shows what the masters do with it.

## Turn your thinking round

How would you draw a circle in an ordinary program?

```text
for each pixel inside the circle: paint it        "circle, go to the pixels"
```

In a shader you can't go anywhere. You *are* one pixel, and all you know is your own position:

```text
how far am I from the centre?  less than r → yellow, otherwise → blue
```

No loop, no list, no neighbours. That sounds poor. But since nobody depends on anybody, all 8 million pixels of a 4K screen can be calculated at once. That's what GPUs are for ([from the basics](../machine/gpu-by-hand.md)).

## Practising without a graphics card

We take the screen to be 32 × 10 letters. The frame around it plays graphics card: it calls the shader once per pixel. The brightness (0 to 1) becomes a character.

The position is given as **uv**: `u` from 0 (left) to 1 (right), `v` from 0 (top) to 1 (bottom). So the picture is the same at every size.

```rust
fn draw(name: &str, shader: impl Fn(f32, f32) -> f32) {               // this part is the "graphics card"
    println!("{name}");
    let (w, h) = (32, 10);
    for y in 0..h {
        let line: String = (0..w).map(|x| {
            let (u, v) = ((x as f32 + 0.5) / w as f32, (y as f32 + 0.5) / h as f32);
            let bright = shader(u, v).clamp(0.0, 1.0);
            [' ', '.', ':', '+', '#', '@'][(bright * 5.0).round() as usize]
        }).collect();
        println!("  |{line}|");
    }
}
fn length(x: f32, y: f32) -> f32 { (x * x + y * y).sqrt() }
fn smoothstep(a: f32, b: f32, x: f32) -> f32 { let t = ((x - a) / (b - a)).clamp(0.0, 1.0); t * t * (3.0 - 2.0 * t) }

fn main() {
    draw("1. my colour is my position", |u, _| u);
    draw("2. a circle", |u, v| if length((u - 0.5) * 1.6, v - 0.5) < 0.35 { 1.0 } else { 0.0 });
    draw("3. with a soft edge", |u, v| 1.0 - smoothstep(0.15, 0.5, length((u - 0.5) * 1.6, v - 0.5)));
    draw("4. eight at once", |u, v| {
        let (cell_u, cell_v) = ((u * 4.0).fract(), (v * 2.0).fract());        // where am I within my cell?
        if length((cell_u - 0.5) * 0.8, cell_v - 0.5) < 0.3 { 1.0 } else { 0.0 }
    });
    let time = 2.0;
    draw("5. waves, at time 2", |u, _v| 0.5 + 0.5 * (u * 12.0 + time).sin());
}
```

```output
1. my colour is my position
  |   .......::::::++++++#######@@@|
  |   .......::::::++++++#######@@@|
  |   .......::::::++++++#######@@@|
  |   .......::::::++++++#######@@@|
  |   .......::::::++++++#######@@@|
  |   .......::::::++++++#######@@@|
  |   .......::::::++++++#######@@@|
  |   .......::::::++++++#######@@@|
  |   .......::::::++++++#######@@@|
  |   .......::::::++++++#######@@@|
2. a circle
  |                                |
  |                                |
  |           @@@@@@@@@@           |
  |          @@@@@@@@@@@@          |
  |         @@@@@@@@@@@@@@         |
  |         @@@@@@@@@@@@@@         |
  |          @@@@@@@@@@@@          |
  |           @@@@@@@@@@           |
  |                                |
  |                                |
3. with a soft edge
  |                                |
  |           ..::::::..           |
  |         .::++####++::.         |
  |        .:+##@@@@@@##+:.        |
  |       ..:+#@@@@@@@@#+:..       |
  |       ..:+#@@@@@@@@#+:..       |
  |        .:+##@@@@@@##+:.        |
  |         .::++####++::.         |
  |           ..::::::..           |
  |                                |
4. eight at once
  |                                |
  |  @@@@    @@@@    @@@@    @@@@  |
  | @@@@@@  @@@@@@  @@@@@@  @@@@@@ |
  |  @@@@    @@@@    @@@@    @@@@  |
  |                                |
  |                                |
  |  @@@@    @@@@    @@@@    @@@@  |
  | @@@@@@  @@@@@@  @@@@@@  @@@@@@ |
  |  @@@@    @@@@    @@@@    @@@@  |
  |                                |
5. waves, at time 2
  |@#+:..   .:++#@@@##+:.    .:+##@|
  |@#+:..   .:++#@@@##+:.    .:+##@|
  |@#+:..   .:++#@@@##+:.    .:+##@|
  |@#+:..   .:++#@@@##+:.    .:+##@|
  |@#+:..   .:++#@@@##+:.    .:+##@|
  |@#+:..   .:++#@@@##+:.    .:+##@|
  |@#+:..   .:++#@@@##+:.    .:+##@|
  |@#+:..   .:++#@@@##+:.    .:+##@|
  |@#+:..   .:++#@@@##+:.    .:+##@|
  |@#+:..   .:++#@@@##+:.    .:+##@|
```

Here it is step by step:

1. **The position as brightness.** Pixels on the left have u near 0 (dark), and those on the right near 1 (bright). You get a gradient, and nobody had to "draw" one.
2. **Distance decides.** `length` is Pythagoras. The 1.6 makes up for the picture being wider than it's high.
3. **`smoothstep`** gives a soft transition instead of yes/no. With a *narrow* transition, that's a smooth edge without stairs.
4. **`fract`** cuts off what's before the decimal point. `u * 4` runs from 0 to 4, `fract` makes of it four times 0 to 1. Every pixel believes that it's in a small picture of its own. So you get the repetition for free.
5. **Time.** The program outside passes in the time, a different one in each frame. The same formula, and the picture moves.

## The same in real

In GLSL, the language of OpenGL, number 2 looks like this. Paste it into shadertoy.com, and it runs on your card:

```glsl
void mainImage(out vec4 colour, in vec2 pixel) {
    vec2 uv = pixel / iResolution.xy;                   // 0..1
    vec2 p = uv - 0.5;                                  // the centre is now (0, 0)
    p.x *= iResolution.x / iResolution.y;               // not an ellipse
    float inside = step(length(p), 0.35);               // 1 or 0
    colour = vec4(mix(vec3(0.1, 0.2, 0.5), vec3(1.0, 0.8, 0.2), inside), 1.0);
}
```

- In OpenGL and on Shadertoy, `uv.y` is 0 at the *bottom*. Others begin at the top. If a picture is upside down, it's this.
- `vec2`, `vec3`, `vec4`: two, three, four numbers together. Colours are (red, green, blue, opacity), from 0 to 1.
- `mix(a, b, t)`: at t = 0 it's a, at t = 1 it's b.
- `iResolution`, `iTime`: values from outside, the same for all pixels. They're called **uniforms**.

Change *one* number, look, change the next. This is how everyone learns it.

## How shaders fit into a game

A 3D model consists of triangles. Two kinds of shader work together:

```text
three corners of a triangle
      │   VERTEX SHADER, once per corner: "Where on the screen am I?"
      ▼
the card finds all pixels within the triangle, and blends the corner values
      │   FRAGMENT SHADER, once per pixel: "What colour am I?"
      ▼
picture
```

The *blending* in the middle is important: if one corner is red and another blue, the pixels in between get the shades in between without asking. It is the same with texture coordinates: each corner says which place in the picture belongs to it, and each pixel gets its own.

And how does light come in? "How directly does my surface face the lamp?" is one multiplication per axis, a **dot product**: `max(dot(normal, to_light), 0.0)`. That's already half of all 3D shading ([light](lighting.md)).

The third kind, the **compute shader**, has nothing to do with pixels. It calculates anything you like, as in CUDA.

## Why shader code looks so strange

- **Keep everything between 0 and 1**, or between −1 and 1. Then things can be multiplied and mixed without converting.
- **Hardly any `if`.** Pixels are processed in groups that carry out the same instruction. If they go different ways, both ways cost time. So shaders use `step`, `mix` and `clamp` instead.
- **No `print`.** To see a value, *make it a colour*: `colour = vec4(vec3(d), 1.0)`. This is how professionals debug too.
- **Short names**: `p` point, `uv` place, `d` distance, `n` normal, `t` time or way along the ray.

"**Compiling shaders**" at the start of a game: the program is translated for *your* graphics card on *your* computer, since each card has its own machine code. If the game does this in the middle of playing, it **stutters**.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Shader | Small program, once per corner or pixel |
| Vertex, fragment, compute shader | For corners; pixels; anything |
| uv | Position from 0 to 1 |
| Uniform | Value from outside, the same for all |
| Interpolation | Blending the corner values across the triangle |
| `mix` / `lerp` | Going from a to b by t |
| `step`, `smoothstep` | Hard; soft threshold |
| GLSL, HLSL, WGSL, MSL | Shader languages: OpenGL/Vulkan, DirectX, the web, Apple |
| Shader stutter | Jerking because of translating while playing |

## Exercises

1. In the Rust program: a ring instead of a disc. Then a vertical stripe in the middle.
2. Let the circle in step 2 wander left and right with `time`.
3. On Shadertoy: two circles. How do you combine "inside A or inside B" without an `if`?
4. Build a chessboard from `floor`.

<details><summary>Answers</summary>

1. With `d` as distance: bright if `(d - 0.35).abs() < 0.05`. The stripe: `(u - 0.5).abs() < 0.1`.
2. Replace `u - 0.5` by `u - 0.5 - 0.3 * time.sin()`.
3. `max(a, b)`. "And" is `min(a, b)` or `a * b`. With distances it's the other way round: the union is `min(d1, d2)`.
4. `(floor(u * 8) + floor(v * 8)) % 2`.

</details>

## Going deeper

- *The Book of Shaders*, Gonzalez Vivo and Lowe: free, with code you can change in the page.
- "An introduction to Shader Art Coding", kishimisu (video, 20 minutes). The best beginning.
