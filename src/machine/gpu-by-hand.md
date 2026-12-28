# SIMD, GPUs and CUDA from the basics

You've heard that GPUs are "faster", that AI needs them, that something is "only for CUDA". This chapter explains from the beginning what's behind it. The [next one](gpu.md) goes into the details.

## One cook, or a thousand helpers

You have to add 1 to each of a million numbers. A normal processor core does this:

```text
fetch the instruction "add" → fetch number 1 → add → store
fetch the instruction "add" → fetch number 2 → add → store
…                                                            a million times
```

But the instruction is *the same* each time. And the numbers have nothing to do with one another: whether number 7 is finished before number 3 doesn't matter. Such work is called **data-parallel**. There are two answers to it:

- **SIMD**: the cook gets a wider knife, and cuts eight carrots with one stroke. But it is still *one* cook.
- **GPU**: a thousand helpers, each of whom can do only simple things, and all follow the same recipe.

## SIMD: the wide knife

**Single instruction, multiple data.** A normal register holds one number. A SIMD register holds, say, 8, side by side in **lanes**. One instruction adds all eight pairs.

```text
        lane 0  1  2  3  4  5  6  7
  a:         3  1  4  1  5  9  2  6
  b:       + 1  1  1  1  1  1  1  1
           ─────────────────────────      ONE instruction
  =          4  2  5  2  6 10  3  7
```

### How does the compiler do this?

You write an ordinary loop. The compiler sees that the rounds don't depend on each other, and rebuilds it. This is called **auto-vectorisation**:

```text
what you wrote:              what the compiler makes of it:

for i = 0 to n-1:            for i = 0 to n-8, in steps of 8:
    c[i] = a[i] + b[i]           load   8 numbers from a[i]
                                 load   8 numbers from b[i]
                                 add    all 8
                                 store  8 numbers to c[i]
                             for the rest (n not divisible by 8):
                                 one at a time, as before
```

It may only do that if it can *prove* that the result stays the same. That's why it gives up with

```text
a[i] = a[i-1] + 1            each round needs the result of the one before
while a[i] != 0: …           nobody knows how many rounds there will be
c[i] = f(a[i])               what does f do? (unless it can look inside)
```

and with `c[i] = a[i] + b[i]`, if `c` could overlap with `a` in memory. Then it adds a check at the start, or you promise it with `restrict`.

### And `if`?

There's only one instruction for all lanes. So how can one lane do something different? By **masks**: calculate *both* results, and choose per lane.

```text
if x > 4:  x = x * 10      else: x = 0

x          3   1   7   5
x > 4      no  no  yes yes        the mask
x * 10     30  10  70  50         calculated for all
0          0   0   0   0          calculated for all
choose     0   0   70  50
```

Keep this picture in mind. The GPU does exactly the same.

## What is a GPU?

A **graphics processing unit** was built for pictures. A screen has millions of pixels, each needs its colour, 60 times a second, and hardly any pixel cares about the others. So one built a chip that does *many* simple calculations at once instead of *one* very quickly.

| | CPU | GPU |
|---|---|---|
| Like | a few brilliant specialists | a huge school class with calculators |
| Good at | one after another, decisions, surprises | the same for everybody, a million times |
| A single thread is | very fast | slow |
| All together | fast | 10–100 times faster, *if the work fits* |

Then researchers noticed that weather, molecules and above all **neural networks** consist of the same kind of work: multiply and add tables of numbers. That's why the maker of graphics cards for games became an AI company.

The GPU is a computer of its own on a card, with *its own memory* (**VRAM**). It doesn't run your program. Your program, on the CPU, sends it data and jobs.

## What is CUDA?

**CUDA** is NVIDIA's system for having a GPU calculate *anything*, not only pictures (2007). The word is used for several things at once, which is confusing:

1. **A language extension**: C++ with a few additional words.
2. **A compiler** for it (`nvcc`).
3. **A driver and runtime** that send jobs to the card.
4. **Libraries**: matrices (cuBLAS), neural networks (cuDNN), and others.

Today, few people write CUDA themselves. PyTorch does it for them. If someone says "it only runs on CUDA", they mean: this needs an NVIDIA card. The others have ROCm/HIP (AMD) and Metal (Apple). There's also **Vulkan** and **WebGPU**, which run on all. CUDA's advantage isn't so much the language, but 15 years of finished, fast libraries.

### The first program

Your program on the CPU is called the **host**, and the GPU the **device**. A function that runs on the GPU is a **kernel**. (It has nothing to do with the operating system's kernel.) You write what *one* helper does:

```text
__global__ void add(const float *a, const float *b, float *c, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;      // which number am I?
    if (i < n) c[i] = a[i] + b[i];                      // my single task
}
```

Where's the loop? There is none. Instead, the kernel is started very many times at once, and each copy (**thread**) asks: *which number am I?* That's the whole change in thinking: **no longer "for all i, do …", but "I am i, I do …"**.

The host does the organising:

```text
int threads = 256, blocks = (n + threads - 1) / threads;       // rounded up

cudaMalloc(&da, n * sizeof(float));                            // 1. space on the GPU (the same for db, dc)
cudaMemcpy(da, a, n * sizeof(float), cudaMemcpyHostToDevice);  // 2. bring the data there
add<<<blocks, threads>>>(da, db, dc, n);                       // 3. start: blocks × threads copies
cudaMemcpy(c, dc, n * sizeof(float), cudaMemcpyDeviceToHost);  // 4. fetch the result
cudaFree(da);                                                  // 5. tidy up
```

These five steps are in *every* GPU program, however large. Step 3 returns immediately, while the GPU is still calculating. The copying in step 4 waits until it's finished. (Otherwise there's `cudaDeviceSynchronize()`.)

### Grid, block, warp, thread

Why "blocks × threads", not simply a million threads? Because the helpers sit in groups:

```text
grid                 the whole job
└── block            up to 1024 threads; work in the same room (an "SM"),
    │                share a small, fast table (shared memory), can wait for each other
    └── warp         32 threads in lockstep: all carry out the same instruction
        └── thread   one helper, with its own number and its own registers
```

Blocks know nothing of each other and run in any order. This is intentional: so the same program runs on a small card (few blocks at a time) and on a large one (many).

You don't need a GPU to understand the numbering. Here's a tiny imitation on the CPU. Look for `my_kernel`: it's written as in CUDA, "I am i".

```c
#include <stdio.h>

enum { BLOCK = 4, WARP = 4 };                               /* real: 256 and 32 */
int blockIdx, threadIdx, instructions;

void my_kernel(const int *a, const int *b, int *c, int n) {
    int i = blockIdx * BLOCK + threadIdx;
    if (i < n) { c[i] = a[i] + b[i]; printf("  block %d, thread %d: I am %d, %d + %d = %d\n", blockIdx, threadIdx, i, a[i], b[i], c[i]); }
    else printf("  block %d, thread %d: I am %d, nothing for me to do\n", blockIdx, threadIdx, i);
}
void launch(int blocks, const int *a, const int *b, int *c, int n) {     /* the GPU does this at the same time */
    for (blockIdx = 0; blockIdx < blocks; blockIdx++)
        for (threadIdx = 0; threadIdx < BLOCK; threadIdx++) my_kernel(a, b, c, n);
}

/* one warp works on: if (x > 4) x *= 10; else x = 0; */
void warp(int *x) {
    int mask[WARP], yes = 0;
    for (int t = 0; t < WARP; t++) yes += mask[t] = x[t] > 4;
    if (yes) { instructions++; for (int t = 0; t < WARP; t++) if (mask[t]) x[t] *= 10; }          /* the others pause */
    if (yes < WARP) { instructions++; for (int t = 0; t < WARP; t++) if (!mask[t]) x[t] = 0; }
}

int main(void) {
    int a[] = {3, 1, 4, 1, 5, 9}, b[] = {10, 10, 10, 10, 10, 10}, c[6], n = 6;
    launch((n + BLOCK - 1) / BLOCK, a, b, c, n);

    int same[] = {7, 5, 9, 6}, mixed[] = {3, 1, 7, 5};
    instructions = 0; warp(same);  printf("all agree:  %d step,  %d %d %d %d\n", instructions, same[0], same[1], same[2], same[3]);
    instructions = 0; warp(mixed); printf("they differ: %d steps, %d %d %d %d\n", instructions, mixed[0], mixed[1], mixed[2], mixed[3]);
}
```

```output
  block 0, thread 0: I am 0, 3 + 10 = 13
  block 0, thread 1: I am 1, 1 + 10 = 11
  block 0, thread 2: I am 2, 4 + 10 = 14
  block 0, thread 3: I am 3, 1 + 10 = 11
  block 1, thread 0: I am 4, 5 + 10 = 15
  block 1, thread 1: I am 5, 9 + 10 = 19
  block 1, thread 2: I am 6, nothing for me to do
  block 1, thread 3: I am 7, nothing for me to do
all agree:  1 step,  70 50 90 60
they differ: 2 steps, 0 0 70 50
```

The last two lines show **divergence**: if the threads of a warp disagree at an `if`, the warp goes through *both* branches one after the other, and part of it pauses each time. The result is right, but it takes longer. It's the mask from SIMD again.

## When is it worth it?

Ask three questions:

1. **Can a million helpers do it independently?** Blurring a picture: yes. "Each step needs the previous result": no.
2. **Do they all do about the same?** Many different `if`s: no.
3. **Is there enough to calculate per number sent?** The way to the card is narrow. *Adding* two arrays isn't worth the trip. Multiplying large matrices is, since for each number sent there are thousands of calculations.

A surprise for beginners is that most GPU programs aren't limited by calculating, but by *fetching the numbers from memory*. That's why adverts for AI chips talk so much about memory bandwidth.

## What people say in forums

- "**It doesn't fit into VRAM**": the model or scene is larger than the card's memory. This is the commonest limit for AI at home.
- "**CUDA out of memory**": the same, as an error message.
- "**CUDA version mismatch**": driver, libraries and program must fit together. The driver has to be at least as new as the program requires.
- "**GPU utilisation is 30%**": the card is waiting, usually for data from the CPU or disk.
- "**Offload some layers**": part of the model stays in normal memory, and is calculated by the CPU. Works, slowly.
- "**Tensor cores, NPU, TPU**": hardware that can *only* multiply matrices, and is even faster at it.

And **shaders**? They are the same thing for pictures: a small program that runs once for each corner or pixel. "I am pixel (x, y), what's my colour?" They have [a chapter of their own](../graphics/shaders-by-hand.md) in the graphics part.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Data-parallel | The same for many independent pieces |
| SIMD, lane | One instruction for a whole row; a place in it |
| Auto-vectorisation | The compiler turns a loop into SIMD |
| Mask | Which lanes take part |
| Host, device | CPU side; GPU side |
| Kernel, launch | Function on the GPU; starting it many times |
| Thread, warp, block, grid | One copy; 32 in lockstep; group with shared memory; the whole job |
| SM | Streaming multiprocessor: the unit on which blocks run |
| CUDA, ROCm, Metal | GPU systems of NVIDIA, AMD, Apple |
| VRAM | The GPU's own memory |
| GPGPU | General calculations on a graphics card |

## Exercises

1. In the program, set `n` to 9 (and lengthen the arrays). How many blocks are started? How many threads have nothing to do?
2. Which loops can be vectorised? (a) `a[i] = b[i] * 2`, (b) `sum += a[i]` with whole numbers, (c) `a[i] = a[i-1] * 2`.
3. A picture is to be made brighter. Write the kernel in words: "I am …".
4. Why is "multiply two 10,000 × 10,000 matrices" ideal for a GPU, and "find a name in a linked list" hopeless?

<details><summary>Answers</summary>

1. 3 blocks, 12 threads, 3 of them idle.
2. (a) yes. (b) yes: one partial sum per lane, and add them up at the end. With floating point numbers only if you allow it (`-ffast-math`), since a different order gives a slightly different result. (c) no.
3. "I am pixel i. I read my value, add 40, limit it to 255, and write it to place i of the new picture."
4. The matrices: 200 million numbers sent, 1 trillion multiplications, all of the same kind. The list: each step only knows where to go after the previous one has been loaded.

</details>

## Going deeper

- "An Even Easier Introduction to CUDA", Mark Harris (NVIDIA blog).
- NVIDIA's CUDA Programming Guide, the first two chapters.
- godbolt.org: compile a loop with `-O3 -march=haswell`, and look for registers called `ymm`. That's SIMD.
- "Making Deep Learning Go Brrrr From First Principles", Horace He.
