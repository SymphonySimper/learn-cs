# Performance for games

Ordinary programs are fast enough if the *average* is right. Games have a deadline, 60 or 120 times a second. A single frame of 40 ms is a visible jerk, no matter how fast the others were.

## First measure

A **frame profiler** (Tracy, RenderDoc, Unreal Insights, Superluminal) shows for each frame who worked for how long on which thread. The first question is always: **CPU or GPU?**

- CPU limit: resolution doesn't matter.
- GPU limit: halve the resolution, and it gets faster.
- **VSync** disguises both: 17 ms becomes 33.

Look at the *worst* frames, not the average. The usual measure is the "1% low". The program shows why:

```rust
fn main() {
    let steady = vec![16.0f64; 600];
    let mut hitchy = vec![13.0f64; 600];
    for i in (0..600).step_by(100) { hitchy[i] = 120.0; }
    for (name, mut t) in [("steady", steady), ("hitchy", hitchy)] {
        let average = 1000.0 * t.len() as f64 / t.iter().sum::<f64>();
        t.sort_by(|a, b| b.total_cmp(a));
        let worst = &t[..t.len() / 100];
        println!("{name}: {average:.0} fps on average, 1% low {:.0} fps", 1000.0 * worst.len() as f64 / worst.iter().sum::<f64>());
    }
}
```

```output
steady: 62 fps on average, 1% low 62 fps
hitchy: 71 fps on average, 1% low 8 fps
```

The average is higher, but the game feels much worse.

## Memory

- **No allocating in the middle of a frame.** An **arena** for each frame: a large block, a pointer that moves forward, and at the end of the frame set it back to the start. Allocating costs one addition, and freeing nothing.

```rust
struct Arena { memory: Vec<u8>, used: usize, peak: usize }
impl Arena {
    fn new(size: usize) -> Self { Arena { memory: vec![0; size], used: 0, peak: 0 } }
    /// Hands out a zeroed range; None if the frame's budget is spent.
    fn alloc(&mut self, size: usize, align: usize) -> Option<std::ops::Range<usize>> {
        let start = self.used.next_multiple_of(align);
        let end = start.checked_add(size).filter(|&e| e <= self.memory.len())?;
        self.memory[start..end].fill(0);
        self.used = end;
        self.peak = self.peak.max(end);
        Some(start..end)
    }
    fn next_frame(&mut self) { self.used = 0; }              // frees everything at once
}

fn main() {
    let mut a = Arena::new(1024);
    for frame in 0..3 {
        let r = a.alloc(10, 1);
        let s = a.alloc(200 * (frame + 1), 16);
        println!("frame {frame}: {r:?} {s:?}");
        a.next_frame();
    }
    let too_much = a.alloc(2000, 1);
    println!("peak {} bytes, too much: {too_much:?}", a.peak);
}
```

```output
frame 0: Some(0..10) Some(16..216)
frame 1: Some(0..10) Some(16..416)
frame 2: Some(0..10) Some(16..616)
peak 616 bytes, too much: None
```

- With garbage collection (C#, Java): reuse objects, no temporary lists, watch the "GC spikes".
- **Pools** for bullets and particles.
- Improve the data layout, as in the architecture chapter. This is often the largest gain of all.

## Threads

- Traditional: game thread → render thread → GPU, each one frame behind. This gives more throughput, but also more latency.
- Today most engines use a **job system**. The frame is a graph of hundreds of small tasks, spread over all cores by work stealing.
- Loading, compiling and decompressing always go in the background.

## Do less

- **Not every frame**: AI of distant enemies 5 times a second, spread over the frames (**time slicing**).
- **LOD for everything**: not only for models, but also for animation, physics, AI, sound.
- **Culling**: what is not visible need not be animated.
- Calculate beforehand: light, visibility, paths.
- **Dynamic resolution**: under load, reduce the resolution a bit rather than the frame rate.

## Typical hitches

| Cause | Remedy |
|---|---|
| Compiling shaders when first used | compile all variants while loading |
| Loading in the main thread | background, in pieces |
| Garbage collection | don't allocate |
| 50 enemies appear at once | spread over 10 frames |
| Physics after a hiccup | limit on steps |

## Loading

SSDs deliver gigabytes per second. The bottleneck is then *unpacking* and many small files. So: large packed files in the form in which they are needed in memory, no parsing (`memcpy` rather than JSON), decompression on the GPU. **Streaming**: always load what will probably be needed soon.

## Budget

Give each area its milliseconds and megabytes, and measure automatically each night with a recorded playthrough. If it gets worse, you know which change it was.

Test on the *weakest* device you support. On a phone, heat is a problem too. After ten minutes it throttles, so 70% load is the real upper limit.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Frame time, budget | Duration; what is allowed |
| 1% low | Mean of the worst hundredth |
| Hitch, stutter | Single jerk; repeated ones |
| Arena, linear allocator | Memory that is freed as a whole |
| Job system, fibers | Small tasks over all cores |
| Time slicing | Spreading over frames |
| Streaming | Loading while playing |
| CPU-/GPU-bound | Who is the bottleneck |
| Thermal throttling | Slower because of heat |

## Exercises

1. Frame time CPU 9 ms, GPU 15 ms. What do you gain if you make the CPU twice as fast?
2. Why are frames per second a bad unit for improvements? Compare 30 → 35 with 200 → 235.
3. Add a second, longer-lived arena to the program, for a level. When is it reset?

<details><summary>Answers</summary>

1. Nothing, except less power consumption.
2. 30 → 35 saves 4.8 ms, 200 → 235 saves 0.7 ms. Calculate in milliseconds.
3. When changing the level. So group memory by how long it is needed: for one frame, for the level, or for the whole game.

</details>

## Going deeper

- "Untangling Lifetimes: The Arena Allocator", Ryan Fleury.
- "Parallelizing the Naughty Dog Engine Using Fibers", Christian Gyrling (GDC talk).
- Casey Muratori's *Performance-Aware Programming* course, and *Handmade Hero*.
