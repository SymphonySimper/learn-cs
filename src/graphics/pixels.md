# Pixels, colour and images

A picture on the screen is a table of numbers. This chapter is about what the numbers mean, for it is there that the most frequent and most invisible mistakes in graphics are made.

## The framebuffer

A **pixel** has three values: red, green, blue. A picture of 1920×1080 with 4 bytes per pixel (the fourth is alpha, or unused) is 8 MB. At 60 frames per second that is half a gigabyte per second, just for showing it.

In memory, the picture is stored row after row: `index = y * width + x`. Usually y points *downwards*. Often there is a **stride**: rows are padded to a round length.

```rust
struct Image { w: usize, h: usize, data: Vec<[f32; 3]> }

impl Image {
    fn new(w: usize, h: usize) -> Self { Image { w, h, data: vec![[0.0; 3]; w * h] } }
    fn set(&mut self, x: usize, y: usize, c: [f32; 3]) { self.data[y * self.w + x] = c; }
    /// The simplest image format there is: header, then bytes. Many viewers open it.
    fn ppm(&self) -> Vec<u8> {
        let mut out = format!("P6 {} {} 255\n", self.w, self.h).into_bytes();
        for c in &self.data { out.extend(c.map(encode)); }
        out
    }
}
/// Linear light 0..1 to an sRGB byte.
fn encode(v: f32) -> u8 {
    let v = v.clamp(0.0, 1.0);
    let s = if v <= 0.0031308 { 12.92 * v } else { 1.055 * v.powf(1.0 / 2.4) - 0.055 };
    (s * 255.0).round() as u8
}

fn main() {
    let mut img = Image::new(64, 16);
    for y in 0..img.h { for x in 0..img.w {
        img.set(x, y, [x as f32 / 63.0, y as f32 / 15.0, 0.2]);
    } }
    let file = img.ppm();                      // std::fs::write("out.ppm", &file)
    println!("{} bytes, starts {:?}", file.len(), String::from_utf8_lossy(&file[..13]));
    println!("half the light is byte {}, not 128", encode(0.5));
}
```

```output
3085 bytes, starts "P6 64 16 255\n"
half the light is byte 188, not 128
```

With this you have all you need for the entire part: a `Vec` of colours and a file.

## Why three numbers?

Light is a mixture of wavelengths, an entire spectrum. The eye has three kinds of cones, and reduces it to three numbers. So three lamps suffice to *deceive* it. Different spectra can look the same (**metamerism**).

Animals with four kinds of cones would find our screens strangely wrong.

## Gamma: the invisible mistake

The eye sees differences in the dark much better than in the bright. If 256 steps were distributed evenly over the *light*, there would be visible stripes in the dark. So a byte is stored on a curve. A value of 128 corresponds to only 22% of the light. This curve is the **sRGB** transfer function, roughly \\( \text{light} = v^{2.2} \\).

The consequence: **you must not calculate with stored values.** Adding, blurring, blending, scaling, lighting: all of that is right only with *light*. So:

1. Decode when reading (sRGB → linear).
2. Calculate, in floating point.
3. Encode when writing.

If you forget it: edges between red and green become dark and muddy, blurs too dark, lighting harsh. Many well-known programs do it wrong. GPUs do the conversion for free, if you declare the texture as `sRGB`. For normal maps and other *data*, don't!

## Alpha

**Alpha** is coverage: how much of the pixel is covered? This is the formula for "A over B" (Porter and Duff, 1984):

\\[ C = \alpha_A C_A + (1 - \alpha_A)\\, C_B \\]

Better is **premultiplied alpha**: store \\( \alpha C \\) instead of \\( C \\). Then

\\[ C' = C'\_A + (1 - \alpha_A)\\, C'\_B \\]

It is associative (layers can be combined in groups), and filtering at the edges works out. Dark or white fringes round cut-out pictures are nearly always missing premultiplication: the colour of invisible pixels has seeped in.

Order matters: transparent things have to be drawn from back to front.

## Colour spaces

- **sRGB** is the usual one. **Display P3** has about a quarter more colours, on newer screens. **Rec. 2020** is for HDR.
- **HSV/HSL**: convenient for colour pickers, but "lightness" there has nothing to do with vision: yellow and blue with the same L look entirely different.
- **OKLab / OKLCH**: equal distances look equal. For gradients and palettes.
- **YCbCr** keeps brightness separate from colour. The eye sees colour details badly, so video stores them at half resolution.

**HDR**: values above 1. The sun is a million times brighter than a shadow. Calculate with real values, and compress to the screen at the end (**tone mapping**).

## Formats

| | |
|---|---|
| PNG | lossless; graphics, screenshots |
| JPEG | lossy; photos. Artefacts around text |
| WebP, AVIF | smaller than JPEG, with alpha |
| SVG | description instead of pixels; sharp at any size |
| EXR | floating point, for film and HDR |
| BC7, ASTC, KTX2 | compressed such that the GPU can read single pixels |

## Resolution and scaling

**Retina, DPR 2**: one CSS pixel consists of 2×2 real ones.

*Enlarging*: between two pixels, invent something. **Nearest** (blocks; right for pixel art), **bilinear** (soft), **bicubic/Lanczos** (sharper).
*Shrinking*: here you must *average* all the source pixels. If you skip some, patterns arise that are not there: **aliasing**, see next chapter.

**Dithering**: if there are too few steps, scatter noise in. The eye forms the mean, and stripes disappear.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Framebuffer | Memory for the picture |
| Stride, pitch | Bytes from one row to the next |
| Channel | One component: R, G, B, A |
| Linear / sRGB | Amount of light / stored on a curve |
| Premultiplied alpha | Colour already multiplied by alpha |
| Gamut | Range of colours that can be shown |
| Bit depth, banding | Steps per channel; visible stripes |
| Tone mapping | From large brightness range to the screen |
| Chroma subsampling, 4:2:0 | Colour at lower resolution |

## Exercises

1. Mix pure red and pure green half and half: once on the bytes, once in linear light. Which bytes result?
2. Write a program that makes the gradient of the example into a file, and look at it.
3. A cut-out picture has a white border when it is scaled down. Why?

<details><summary>Answers</summary>

1. (128, 128, 0), a muddy olive, against (188, 188, 0), a yellow as with real light.
3. The transparent pixels are stored as white with alpha 0. When averaging, their white is mixed in. Premultiply first.

</details>

## Going deeper

- "What every coder should know about gamma", John Novak.
- "Alpha Compositing", Bartosz Ciechanowski: interactive. All of his articles are outstanding.
- "A perceptual color space for image processing", Björn Ottosson (OKLab).
