# Compression

A minute of uncompressed 4K video at 30 pictures per second is 45 GB. A streaming service sends about 100 MB for it. This chapter explains how a factor of 400 comes about, and where the limit is.

## Two kinds

**Lossless**: the data are exactly the same afterwards. Use it for text, programs and databases. It usually saves a factor of 2–5.
**Lossy**: throw away what nobody notices. Use it for pictures, sound and video. It saves a factor of 10–500.

And there is an unbreakable limit. **No method makes every file smaller**: there are \\( 2^n \\) files of length n, and fewer shorter ones. For anything that shrinks, something else must grow. It works only because real data have *patterns*. Encrypted or random data cannot be compressed. So compress *first*, and encrypt *afterwards*.

## Entropy: the limit

From information theory: a symbol with probability \\( p \\) carries \\( \log_2(1/p) \\) bits. The average is the **entropy**, and on average no code gets below it.

**Huffman** (algorithms part): short codes for frequent symbols. Weakness: whole bits. If a symbol has 99%, it "deserves" 0.015 bits, and gets 1.

**Arithmetic coding** and **ANS** do it with fractions of bits, practically at the limit. ANS (Jarek Duda, 2009) is in zstd and nearly everything new.

## Repetitions: LZ77

"The cat sat on the cat" → `The cat sat on the` + "go back 15, copy 4".

```rust
#[derive(Debug)]
enum Token { Byte(u8), Copy { back: usize, length: usize } }

fn compress(data: &[u8]) -> Vec<Token> {
    let (mut out, mut i) = (vec![], 0);
    while i < data.len() {
        let mut best = (0, 0);
        for start in i.saturating_sub(4096)..i {                   // real ones use a hash table here
            let length = (0..data.len() - i).take_while(|&k| data[start + k] == data[i + k]).count().min(255);
            if length > best.1 { best = (i - start, length); }
        }
        if best.1 >= 4 { out.push(Token::Copy { back: best.0, length: best.1 }); i += best.1; }
        else { out.push(Token::Byte(data[i])); i += 1; }
    }
    out
}
fn expand(tokens: &[Token]) -> Vec<u8> {
    let mut out = vec![];
    for t in tokens {
        match *t {
            Token::Byte(b) => out.push(b),
            Token::Copy { back, length } => for _ in 0..length { out.push(out[out.len() - back]); }
        }
    }
    out
}

fn main() {
    for text in ["she sells sea shells, he sells sea salt", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "every letter new: jkq"] {
        let tokens = compress(text.as_bytes());
        assert_eq!(expand(&tokens), text.as_bytes());
        let size: usize = tokens.iter().map(|t| match t { Token::Byte(_) => 9, _ => 1 + 12 + 8 }).sum();
        println!("{} bits -> {size} bits, {} copies", text.len() * 8, tokens.iter().filter(|t| matches!(t, Token::Copy { .. })).count());
    }
}
```

```output
312 bits -> 231 bits, 2 copies
320 bits -> 30 bits, 1 copies
168 bits -> 189 bits, 0 copies
```

Look at the row of `a`: "go back 1, copy 39". The source overlaps with the target, and it works, since it is copied byte by byte. That's how LZ77 also covers runs.

**DEFLATE** (used in ZIP, gzip and PNG) is LZ77 followed by Huffman coding. The others are variations of the same idea:

| | Speed | Ratio | |
|---|---|---|---|
| LZ4 | extremely fast | low | memory, network, games |
| zstd | fast | good | **the default today** |
| gzip | moderate | moderate | works everywhere |
| Brotli | slow to compress | very good | web |
| xz | very slow | the best | archives |

Decompressing is fast with all LZ methods, no matter how long you searched.

For many small similar things: train a **dictionary** beforehand (zstd).

## Transform first

Before the actual compression, bring data into a form in which it has more patterns: **differences** instead of values (time series), columns instead of rows, *predict and store only the error* (PNG guesses each pixel from its neighbours). In general: **a good prediction is good compression.** The better you can guess the next symbol, the fewer bits it needs. That's the same as language models do, and indeed they are excellent compressors.

## Pictures: JPEG

1. Convert RGB to YCbCr, and store the colour at half the resolution. This saves 50%, and nobody sees it.
2. Blocks of 8×8, **DCT** for each (a real-valued relative of Fourier). Most of the energy lies in few low frequencies.
3. **Quantise**: divide by a table, and round. High frequencies become 0. *Here, and only here*, something is lost.
4. Read in a zigzag, runs of zeros, Huffman.

```rust
use std::f64::consts::PI;
fn dct(x: &[f64]) -> Vec<f64> {
    let n = x.len() as f64;
    (0..x.len()).map(|k| {
        let scale = if k == 0 { (1.0 / n).sqrt() } else { (2.0 / n).sqrt() };
        scale * x.iter().enumerate().map(|(i, v)| v * (PI * (i as f64 + 0.5) * k as f64 / n).cos()).sum::<f64>()
    }).collect()
}
fn idct(c: &[f64]) -> Vec<f64> {
    let n = c.len() as f64;
    (0..c.len()).map(|i| c.iter().enumerate().map(|(k, v)| {
        let scale = if k == 0 { (1.0 / n).sqrt() } else { (2.0 / n).sqrt() };
        scale * v * (PI * (i as f64 + 0.5) * k as f64 / n).cos()
    }).sum()).collect()
}

fn main() {
    let row = [52.0, 55.0, 61.0, 70.0, 79.0, 88.0, 94.0, 97.0];            // eight neighbouring pixels
    let freq = dct(&row);
    let stored: Vec<i32> = freq.iter().enumerate().map(|(k, v)| (v / (4.0 + 6.0 * k as f64)).round() as i32).collect();
    let back: Vec<f64> = idct(&stored.iter().enumerate().map(|(k, v)| *v as f64 * (4.0 + 6.0 * k as f64)).collect::<Vec<_>>());
    println!("frequencies {freq:.0?}\nstored      {stored:?}\nafterwards  {back:.0?}");
}
```

```output
frequencies [211, -47, -0, 1, 0, 0, -0, -0]
stored      [53, -5, 0, 0, 0, 0, 0, 0]
afterwards  [50, 54, 61, 70, 80, 89, 96, 99]
```

Two or three small numbers rather than eight, and an error of a few brightness steps.

Text and sharp edges need all frequencies, so there JPEG shows flickering. Use PNG for those. WebP and AVIF come from video codecs: larger flexible blocks, prediction from neighbours, arithmetic coding.

## Sound: MP3, AAC, Opus

**Psychoacoustics**: a loud tone makes quiet ones beside it inaudible (**masking**), also shortly before and after it. Transform into frequencies, calculate what is masked, and quantise it coarsely. The noise is still there, but where you cannot hear it.

**Opus** is today's best general one, from 6 kbit/s speech to transparent music at 128, with low latency.

For lossless sound there is **FLAC**. It predicts each value linearly, and stores the small error compactly. The file is about 60% of the original size.

## Practical matters

- Don't compress twice. JPEG in ZIP brings nothing.
- **Decompression bomb**: 42 KB becomes petabytes. Set limits when unpacking foreign data.
- **CRIME/BREACH**: compression reveals secrets through the *length*, if an attacker can mix in their own text beside them.
- Each time you save a JPEG, it gets worse. Keep the original.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Entropy coding | Few bits for likely things (Huffman, ANS) |
| Dictionary coding | References to earlier text (LZ) |
| Window | How far back one may refer |
| DCT, quantisation | Into frequencies; coarser rounding |
| Rate–distortion | Size against error |
| Perceptual coding | Leaving out what cannot be perceived |
| Transparent | Can't be distinguished from the original |
| Generation loss | Damage by repeated saving |
| CBR, VBR | Constant, variable bit rate |

## Exercises

1. Compress `/dev/urandom`, a program and a log file with `zstd`. Explain the differences.
2. What is the entropy of a fair coin, and of one with 90% heads?
3. Why is it worthwhile to sort data before compressing?

<details><summary>Answers</summary>

2. 1 bit; \\( -0.9\log_2 0.9 - 0.1\log_2 0.1 = 0.47 \\) bits.
3. Similar things stand together: longer matches, smaller differences, longer runs.

</details>

## Going deeper

- *Information Theory, Inference, and Learning Algorithms*, David MacKay. Free online, brilliant.
- "Compressor Head" (Google, video series).
- "Unraveling the JPEG", Omar Shehata (interactive).
