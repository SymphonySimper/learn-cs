# Audio programming

Sound is air pressure over time. In the computer: a list of numbers, 48,000 per second. This chapter makes tones, effects and a small synthesiser, and shows why audio code has especially strict rules.

## The callback

The sound card has a small buffer. When it is nearly empty, it calls you: "I need 256 numbers, *now*." At 48 kHz, that is every 5.3 ms. If you are late, there is a **crackle** (underrun). Everybody hears that, much more clearly than a missed picture.

So in the audio thread it is **forbidden** to: allocate memory, take locks, read files, output text, wait for anything. Everything that *might* take long. Communicate with the rest of the program through lock-free queues or atomics.

A small buffer gives low latency, but a high risk of gaps in the sound. For playing music, one wants under 10 ms; for a film it doesn't matter.

## Making tones

An oscillator is a **phase** that goes from 0 to 1, and a function of it. A sine sounds pure. A sawtooth sounds sharp, because it contains all overtones. A square wave sounds hollow, because it contains only the odd ones.

The **envelope** (ADSR) has four stages: attack, decay, sustain and release. It determines whether something sounds like a piano or like a violin. Without soft edges it clicks, because a jump contains all frequencies.

```rust
use std::f32::consts::TAU;
const RATE: f32 = 48_000.0;

fn envelope(t: f32, length: f32) -> f32 {
    let (attack, decay, sustain, release) = (0.01, 0.08, 0.6, 0.1);
    let held = if t < attack { t / attack }
        else if t < attack + decay { 1.0 - (1.0 - sustain) * (t - attack) / decay }
        else { sustain };
    held * ((length + release - t) / release).clamp(0.0, 1.0)
}

/// MIDI: 69 is A at 440 Hz, 12 semitones are twice the frequency.
fn frequency(note: i32) -> f32 { 440.0 * 2f32.powf((note - 69) as f32 / 12.0) }

struct Voice { phase: f32, low: f32 }
impl Voice {
    fn next(&mut self, hz: f32, cutoff: f32) -> f32 {
        self.phase = (self.phase + hz / RATE).fract();          // go on from where we were: no click
        let saw = 2.0 * self.phase - 1.0;
        self.low += (1.0 - (-TAU * cutoff / RATE).exp()) * (saw - self.low);      // low-pass
        self.low
    }
}

fn wav(samples: &[f32]) -> Vec<u8> {
    let bytes = samples.len() as u32 * 2;
    let mut out = Vec::new();
    out.extend(b"RIFF"); out.extend((36 + bytes).to_le_bytes()); out.extend(b"WAVEfmt ");
    out.extend(16u32.to_le_bytes()); out.extend(1u16.to_le_bytes()); out.extend(1u16.to_le_bytes());
    out.extend((RATE as u32).to_le_bytes()); out.extend((RATE as u32 * 2).to_le_bytes());
    out.extend(2u16.to_le_bytes()); out.extend(16u16.to_le_bytes());
    out.extend(b"data"); out.extend(bytes.to_le_bytes());
    for s in samples { out.extend(((s.clamp(-1.0, 1.0) * 32767.0) as i16).to_le_bytes()); }
    out
}

fn main() {
    let melody = [60, 62, 64, 65, 67, 67, 69, 69, 69, 69, 67];
    let step = (0.25 * RATE) as usize;
    let mut song = vec![0.0f32; step * (melody.len() + 4)];
    for (i, &note) in melody.iter().enumerate() {
        let mut voice = Voice { phase: 0.0, low: 0.0 };
        for n in 0..step + 4800 {                               // notes overlap: simply add
            let t = n as f32 / RATE;
            song[i * step + n] += 0.3 * voice.next(frequency(note), 400.0 + 3000.0 * envelope(t, 0.1)) * envelope(t, 0.25);
        }
    }
    let delay = (0.3 * RATE) as usize;                          // echo: an old output, mixed in again
    for n in delay..song.len() { song[n] += 0.35 * song[n - delay]; }
    let file = wav(&song);                                       // std::fs::write("song.wav", &file)
    let peak = song.iter().fold(0.0f32, |m, s| m.max(s.abs()));
    println!("{:.2} s, {} KB, peak {peak:.2}, C4 = {:.1} Hz", song.len() as f32 / RATE, file.len() / 1024, frequency(60));
}
```

```output
3.75 s, 351 KB, peak 0.45, C4 = 261.6 Hz
```

Write the file to disk and listen to it. There is a whole synthesiser in it.

## Kinds of synthesis

- **Subtractive**: something with many overtones, then filter (above).
- **Additive**: add up sines.
- **FM**: one oscillator modulates the frequency of another. Bells, the sound of the 1980s.
- **Wavetable, sampling**: play recorded waves.
- **Physical**: simulate a real string. **Karplus–Strong**: a delay line filled with noise, whose output is averaged and fed back, sounds like a plucked guitar. Five lines.

A naive sawtooth has overtones above half the sample rate, and so aliasing. Good synthesisers round off the corners (**PolyBLEP**) or compute at a multiple of the rate.

## Loudness

The ear works logarithmically. At −6 dB the amplitude is half as large, but it takes about −10 dB to sound *half as loud*. So a volume control should not be linear. Values above 1.0 get cut off (**clipping**) and sound awful. A **limiter** prevents it. Two simultaneous sources add up, so leave a reserve (**headroom**).

**LUFS** measures *perceived* loudness; streaming services normalise to about −14.

## Effects

- **Delay, echo**: play the sound again a little later, from a circular buffer.
- **Reverb**: many echoes, densely packed. Comb and all-pass filters, or convolution with a real room.
- **Chorus, flanger**: a delayed copy whose delay wobbles.
- **Compressor**: turn down loud parts, so that quiet ones can be louder.
- **EQ**: a few **biquad** filters (IIR, second order).

## Space

- **Panning**: a different volume on the left and right, at constant *power* (`cos`, `sin`).
- **Distance**: a sound gets quieter with 1/r, and also duller.
- **Doppler**: the delay changes as it moves.
- **HRTF**: filters measured at real ears. Through headphones, sounds then come from above or behind.

## In games

- Mix hundreds of possible sources, but only play the 32 most important (**voice limiting**).
- Vary pitch and volume by ±5%, or else footsteps sound like a machine gun.
- **Ducking**: music gets quieter when somebody talks.
- **Adaptive music**: layers are faded in with the tension.
- Ready-made libraries are FMOD and Wwise. In Rust there are `cpal` (low level) and `kira`.

## Language and hearing

**Pitch detection**: autocorrelation: at which shift does the signal resemble itself? **MFCC / mel spectrogram**: a spectrogram on a scale like that of the ear, the input to almost every speech model.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Buffer size, underrun, xrun | Block length; too late |
| Frame | One sample for each channel |
| Oscillator, phase, envelope | Wave generator; position; volume curve |
| Overtone, harmonic | Multiples of the fundamental |
| Cutoff, resonance | Where the filter begins; emphasis there |
| Dry / wet | Without / with effect |
| MIDI | Notes as data, not as sound |
| DAW, VST | Recording studio as a program; plugins for it |
| dBFS, LUFS | Relative to the maximum; perceived |

## Exercises

1. Write Karplus–Strong.
2. In `next`, use `(t * hz).fract()` instead of a phase that is carried on. When does that go wrong?
3. You change the volume in the UI thread and hear clicking. Why?

<details><summary>Answers</summary>

1. `buf` with RATE/hz random values; `out = buf[i]; buf[i] = 0.996 * 0.5 * (buf[i] + buf[(i+1) % n]); i = (i+1) % n`.
2. When `hz` changes: the phase jumps. And with a large t, `f32` becomes imprecise.
3. A jump in amplitude between two blocks. Move smoothly to the new value over a few milliseconds.

</details>

## Going deeper

- *The Audio Programming Book*, Boulanger and Lazzarini; *Designing Sound*, Andy Farnell.
- "Real-time audio programming 101: time waits for nothing", Ross Bencina.
- learningsynths.ableton.com: play with it in the browser.
