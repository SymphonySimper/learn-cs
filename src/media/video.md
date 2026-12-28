# Video and streaming

Video is pictures in sequence, and between two pictures hardly anything changes. That is the entire secret. All the rest is the question of how to exploit it thoroughly.

## Three kinds of picture

- **I** (intra, keyframe): on its own, like a JPEG. Large.
- **P** (predicted): "like the previous one, except …". It needs about a tenth of the space.
- **B** (bidirectional): refers to earlier *and later* ones. It is smaller still. For this, pictures are stored in a different order from how they are shown.

A **GOP** (group of pictures) goes from one I to the next. You can only jump to an I-frame. That is why seeking in a video sometimes lands beside the place. If a packet is lost, the picture smears until the next I.

## Motion

"What changed?" would be too much if the camera pans: everything. So for each block: "Where was this in the last picture?" (**motion vector**). Send only the vector and the small remaining error.

```rust
const W: usize = 48;
const H: usize = 16;
const B: usize = 8;
type Frame = Vec<i32>;

fn scene(shift: usize) -> Frame {                                  // a textured background, panning
    (0..W * H).map(|i| {
        let (x, y) = (i % W + shift, i / W);
        ((x * 37 + y * 91) ^ (x * y)) as i32 % 64 + if (x / 7 + y / 5) % 2 == 0 { 100 } else { 0 }
    }).collect()
}
fn cost(now: &Frame, before: &Frame, bx: usize, by: usize, dx: i32, dy: i32) -> Option<i32> {
    let mut sum = 0;
    for y in by..by + B { for x in bx..bx + B {
        let (sx, sy) = (x as i32 + dx, y as i32 + dy);
        if !(0..W as i32).contains(&sx) || !(0..H as i32).contains(&sy) { return None; }
        sum += (now[y * W + x] - before[sy as usize * W + sx as usize]).abs();
    } }
    Some(sum)
}

fn main() {
    let (before, now) = (scene(0), scene(3));
    let (mut without, mut with) = (0, 0);
    for by in (0..H).step_by(B) {
        for bx in (0..W).step_by(B) {
            let (best, v) = (-4..=4).flat_map(|dy| (-4..=4).map(move |dx| (dx, dy)))
                .filter_map(|(dx, dy)| Some((cost(&now, &before, bx, by, dx, dy)?, (dx, dy))))
                .min_by_key(|(c, v)| (*c, v.0 * v.0 + v.1 * v.1)).unwrap();
            without += cost(&now, &before, bx, by, 0, 0).unwrap();
            with += best;
            print!("{:>9}", format!("{v:?}"));
        }
        println!();
    }
    println!("difference to store: {without} without motion, {with} with");
}
```

```output
   (3, 0)   (3, 0)   (3, 0)   (3, 0)   (3, 0)  (-4, 4)
   (3, 0)   (3, 0)   (3, 0)   (3, 0)   (3, 0) (-4, -4)
difference to store: 42946 without motion, 5060 with
```

Almost all blocks say "3 to the right". Only the blocks at the edge see something new. The encoder's search is the expensive part. The decoder only copies. This is why encoding is often a hundred times slower than decoding.

## A codec as a whole

For each block, the encoder tries several possibilities. It can predict the block from its neighbours, or from another picture with a motion vector, or divide it into smaller blocks. The cheapest one wins, measured by error + λ × bits (**rate–distortion optimisation**). What is left over is transformed (DCT), quantised and coded arithmetically. At the end, a **deblocking** filter smooths the block edges.

| Codec | | |
|---|---|---|
| **H.264** / AVC | 2003 | plays everywhere |
| **H.265** / HEVC | 2013 | −40%; patents are a mess |
| **VP9** | 2013 | open; YouTube |
| **AV1** | 2018 | −30% on top; open; spreading in hardware |
| **H.266** / VVC | 2020 | even better, little support |

**Codec ≠ container.** MP4, MKV and WebM are boxes that hold video, sound and subtitles with timestamps. "The file is MP4" says nothing about whether your device can play it.

## Using FFmpeg

```bash
ffmpeg -i in.mov -c:v libx264 -crf 20 -preset slow -c:a aac -b:a 160k -movflags +faststart out.mp4
```

- **CRF** asks for a constant *quality*. A lower number is better, and 18–23 is usual. Better than a fixed bit rate for files.
- **Preset**: says how long the encoder may search. A slow preset gives a smaller file at the same quality.
- `faststart` puts the index at the beginning, so that playing begins immediately in the browser.
- `-c copy` repacks without encoding again: without loss, in seconds.

## Streaming

**HLS** and **DASH**, from the network part: segments of 2–6 seconds, in several qualities, plus a list. The player measures and chooses (**ABR**).

Simple rule: choose by *how full the buffer is*. If it is almost empty, take the lowest quality. If it is full, take the best. This works better than guessing the bandwidth.

**Latency** adds up: encoding + segment length × 3 + CDN + buffer = 10–30 s with plain HLS. **Low-latency HLS**: 2–5 s. **WebRTC**: under 0.5 s, more expensive to distribute.

**Live** is harder: no second pass, no B-frames looking far ahead, and what is late is lost.

**DRM** (Widevine, FairPlay): segments are encrypted, and the key is given to a protected area of the device. It keeps honest people honest.

## Sound and picture together

People notice if the sound comes 45 ms too early or 125 ms too late. The sound clock leads, since a leap in sound is worse than a repeated picture. Each packet has a **PTS** (when to show) and a **DTS** (when to decode). They differ because of B-frames.

**24, 30, 60**: 24 pictures on a 60 Hz screen? Alternately 2 and 3 times each (*pulldown*), visible as slight judder.

## Quality

**PSNR** compares pixels, and corresponds poorly to the eye. **SSIM** compares structure. **VMAF** (Netflix) is a model trained on people's judgement.

**Per-title encoding**: an animated film needs a third of the bits of a football match. So determine the ladder of qualities for each film anew.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Codec, container | Method; box |
| I/P/B-frame, GOP | Kinds of picture; group |
| Motion compensation | Shifted copying |
| Bit rate, CRF | Bits per second; quality target |
| Transcode, remux | Encode again; only repack |
| ABR, ladder | Adaptive quality; its steps |
| PTS, DTS | Time of showing; of decoding |
| Interlaced, progressive | Half pictures; whole ones |
| NVENC, VAAPI | Encoding in hardware: fast, slightly larger |

## Exercises

1. Look at a video with `ffprobe -show_frames`. How far apart are the I-frames? What is the ratio of sizes?
2. Why does confetti look terrible on a stream?
3. You cut a video without encoding again, and the first second is broken. Why?

<details><summary>Answers</summary>

2. Every piece moves differently, nothing can be predicted, and the bit rate is limited.
3. The cut lies between two I-frames, so the reference is missing. Cut at keyframes, or encode the beginning again.

</details>

## Going deeper

- "Digital video introduction", Leandro Moreira (GitHub): the best start.
- "How Modern Video Compression Algorithms Actually Work", Jasper Schellingerhout and others; the AV1 overview papers.
- howvideo.works.
