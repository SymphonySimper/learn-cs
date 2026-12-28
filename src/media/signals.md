# Signals, sampling and the Fourier transform

Sound, pictures, radio, heartbeat: quantities that change over time or space. How do you get them into a computer, and what can you find in them there? The answer rests on two ideas, both of them surprising.

## Sampling

Measure at regular intervals: a CD does so 44,100 times a second, with 16 bits each. You would think something gets lost between the points. But:

> **Sampling theorem** (Nyquist, Shannon): if a signal contains no frequencies of \\( B \\) or above, it is *completely* determined by samples at a rate of \\( 2B \\). Nothing is lost between them.

People hear sounds up to 20 kHz. So 44.1 kHz suffices.

What if there are higher frequencies? Then they do not vanish but appear as *false low* ones: **aliasing**.

```rust
use std::f64::consts::TAU;
fn main() {
    let rate = 10.0;
    for f in [1.0, 9.0, 11.0] {
        let samples: Vec<String> = (0..8).map(|n| format!("{:>5.2}", (TAU * f * n as f64 / rate).cos())).collect();
        println!("{f:>4} Hz: {}", samples.join(" "));
    }
}
```

```output
   1 Hz:  1.00  0.81  0.31 -0.31 -0.81 -1.00 -0.81 -0.31
   9 Hz:  1.00  0.81  0.31 -0.31 -0.81 -1.00 -0.81 -0.31
  11 Hz:  1.00  0.81  0.31 -0.31 -0.81 -1.00 -0.81 -0.31
```

Three different tones, the same samples. Afterwards nobody can tell them apart. So a filter must cut off everything above \\( B \\) **before** sampling. It is the same phenomenon as steps at edges in graphics, and wheels turning backwards in films.

**Quantisation**: rounding to 16 bits is like a faint noise. Each bit gives 6 dB of distance: 16 bits, 96 dB.

## The Fourier transform

The second idea: *every* signal is a sum of sine waves. The **Fourier transform** says how much of each frequency is in it. It is a change of basis from linear algebra: from "value at each moment" to "strength of each frequency".

\\[ X_k = \sum_{n=0}^{N-1} x_n \\, e^{-2\pi i \\, k n / N} \\]

In words: multiply the signal by a wave of frequency \\( k \\), and add up. If it is contained, the products add up. If not, they cancel out. (The complex number contains strength *and* shift, as in the maths part.)

Directly this costs \\( N^2 \\). The **FFT** (Cooley and Tukey 1965, but already Gauss in 1805) divides into even and odd places, and gets by with \\( N \log N \\). For a million values, that is a factor of 50,000. Without it, there would be no digital radio, no MP3, no MRI in seconds.

```rust
use std::f64::consts::TAU;
type C = (f64, f64);
fn mul(a: C, b: C) -> C { (a.0 * b.0 - a.1 * b.1, a.0 * b.1 + a.1 * b.0) }

fn fft(x: &[C]) -> Vec<C> {
    let n = x.len();
    if n == 1 { return x.to_vec(); }
    let half = |start: usize| fft(&x.iter().skip(start).step_by(2).copied().collect::<Vec<_>>());
    let (even, odd) = (half(0), half(1));
    let mut out = vec![(0.0, 0.0); n];
    for k in 0..n / 2 {
        let angle = -TAU * k as f64 / n as f64;
        let t = mul((angle.cos(), angle.sin()), odd[k]);
        out[k] = (even[k].0 + t.0, even[k].1 + t.1);
        out[k + n / 2] = (even[k].0 - t.0, even[k].1 - t.1);
    }
    out
}

fn main() {
    let (n, rate) = (1024, 8192.0);                       // one eighth of a second
    // Which key was pressed? Telephone keys are two tones at the same time.
    let signal: Vec<C> = (0..n).map(|i| {
        let t = i as f64 / rate;
        let noise = ((i * 7919) % 101) as f64 / 101.0 - 0.5;
        ((TAU * 770.0 * t).sin() + (TAU * 1336.0 * t).sin() + noise, 0.0)
    }).collect();
    let mut peaks: Vec<(f64, f64)> = fft(&signal)[..n / 2].iter().enumerate()
        .map(|(k, c)| (c.0.hypot(c.1), k as f64 * rate / n as f64)).collect();
    peaks.sort_by(|a, b| b.0.total_cmp(&a.0));
    let mut top = [peaks[0].1, peaks[1].1];
    top.sort_by(f64::total_cmp);
    println!("strongest: {top:?} Hz, so key 5 (770 + 1336)");
}
```

```output
strongest: [768.0, 1336.0] Hz, so key 5 (770 + 1336)
```

**Resolution**: with 1/8 s of signal, you distinguish frequencies 8 Hz apart. Better in frequency means worse in time. That's not a flaw in the method but mathematics, and the same as Heisenberg's uncertainty principle.

**Spectrogram**: divide into short overlapping pieces, FFT for each, side by side as a picture. Time to the right, frequency upwards. Speech recognition looks at this picture. Each piece is faded in and out softly (**window**), otherwise the cuts create false frequencies.

## Convolution

\\[ (x \ast h)\_n = \sum_k x_k \\, h_{n-k} \\]

A sliding weighted sum. Blur, echo, edge detection, reverberation, and the "C" in CNN.

The bridge between the two ideas: **convolution in time = multiplication in frequency.** So for long filters: FFT, multiply, back.

Every linear, time-invariant system is completely described by its **impulse response**. Clap once in a cathedral and record it. Convolve this with any music, and it sounds as if played there.

## Filters

- **Low-pass**: remove high ones (smooth, blur). **High-pass**: remove low ones. **Band-pass**: keep only one range.
- **FIR**: weighted sum of the last inputs. Always stable.
- **IIR**: also uses its own outputs. Few steps, sharp effect, can become unstable. The simplest one is `y += a * (x - y)`, the exponential average.

## In two dimensions

The same works for pictures. "Frequency" is then how fast the brightness changes in space. A smooth sky has low frequencies, and grass has high ones. JPEG discards the high ones.

## Where it is used

Finding rhythm and pitch, removing a hum of 50 Hz, OFDM in Wi-Fi and 5G (hundreds of narrow frequencies at the same time), MRI, multiplying large numbers, solving differential equations, recognising songs (Shazam: pairs of peaks in the spectrogram as a hash).

## Jargon you can now read

| Term | Meaning |
|---|---|
| Sample rate, bit depth | Measurements per second; steps |
| Nyquist frequency | Half the sample rate |
| Aliasing | High ones pretend to be low |
| ADC, DAC | Converter in, out |
| Spectrum, bin | Strength over frequency; one frequency slot |
| FFT, STFT | Fast transform; in short pieces |
| Convolution, kernel | Sliding weighted sum; the weights |
| Impulse response | Answer to a click |
| FIR, IIR | Without, with feedback |
| Decibel | \\( 20 \log_{10} \\) of the ratio of amplitudes |

## Exercises

1. A tone of 30 kHz is sampled at 44.1 kHz without a filter. What do you hear?
2. Write the naive transform, and compare the time for N = 4096.
3. How long does a recording have to be for you to distinguish 440 Hz from 441 Hz?

<details><summary>Answers</summary>

1. 44.1 − 30 = 14.1 kHz.
3. About one second.

</details>

## Going deeper

- "But what is the Fourier Transform?", 3Blue1Brown.
- *The Scientist and Engineer's Guide to Digital Signal Processing*, Steven Smith. Free online, with hardly any prerequisites.
- *Think DSP*, Allen Downey: with Python.
