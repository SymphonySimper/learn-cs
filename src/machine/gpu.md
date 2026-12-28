# SIMD, GPUs and accelerators

If this is new to you, begin with [SIMD, GPUs and CUDA from the basics](gpu-by-hand.md).

If you must do the same thing to a million numbers, fetching and decoding the same instruction a million times is a waste. Data parallelism is the cure, in two sizes: SIMD inside a CPU core, and the GPU.

## SIMD

**Single instruction, multiple data**: one instruction works on a whole vector register.

```text
 [ a0 | a1 | a2 | a3 | a4 | a5 | a6 | a7 ]
+[ b0 | b1 | b2 | b3 | b4 | b5 | b6 | b7 ]      one instruction, 8 floats
=[ c0 | c1 | c2 | c3 | c4 | c5 | c6 | c7 ]
```

| Name | Where | Width |
|---|---|---|
| SSE | x86, always there | 128 bits |
| AVX2 | x86 since about 2013 | 256 |
| AVX-512 | servers, some desktops | 512 |
| NEON | ARM | 128 |
| SVE | newer ARM | varies by chip |

Compilers **auto-vectorise** simple loops at `-O2` or `-O3`. What stops them:

- **possible aliasing**: two pointers may overlap, so the order matters. In C, `restrict` promises that they do not.
- **floating point sums**, because regrouping changes the result;
- **branches and function calls** inside the loop;
- **early exits**.

With GCC and Clang you can write vectors directly, without assembly:

```c
#include <stdio.h>

typedef float v8 __attribute__((vector_size(32)));   /* 8 floats */

int main(void) {
    v8 x = {1, 2, 3, 4, 5, 6, 7, 8};
    v8 y = x * x + 1.0f;                  /* every lane at once */
    v8 big = (v8)((y > 20.0f) & (__typeof__(y > 20.0f))y);   /* keep only > 20 */
    for (int i = 0; i < 8; i++) printf("%g ", big[i]);
    printf("\n");
}
```

```output
0 0 0 0 26 37 50 65
```

There is no `if` per lane. You compute a **mask** and combine. That is the SIMD way of thinking, and it is the GPU way too.

SIMD is not only for numbers. simdjson parses gigabytes of JSON per second by looking at 32 or 64 characters at once.

## The GPU

Drawing an image means running the same small program for millions of pixels, all independent. A **GPU** (graphics processing unit) is built for that. It turned out that simulations and neural networks look the same.

| | CPU | GPU |
|---|---|---|
| Cores | 8 to 128, large and clever | thousands of small lanes |
| Spends its area on | caches, prediction, out-of-order | arithmetic |
| Aims at | low latency for one task | high throughput for many |
| Threads | a few per core | tens of thousands in flight |
| Memory bandwidth | about 100 GB/s | 500 to several thousand GB/s |

When a CPU core waits for memory, it tries to look busy by guessing ahead. When a GPU thread waits, the hardware switches to another of its many threads. It **hides latency with parallelism**.

## How a GPU runs code

You write a function for *one* element, a **kernel** (no relation to the kernel of an operating system) or a shader:

```c
// one instance runs per index i: roughly what CUDA code looks like
void saxpy(int i, float a, const float *x, float *y) {
    y[i] = a * x[i] + y[i];
}
```

The GPU runs it for a million values of i. Threads are bundled into groups of 32 (NVIDIA: a **warp**) or 32/64 (AMD: a **wavefront**) that go through the same instructions together. This model is called **SIMT**, single instruction, multiple threads.

**Divergence.** If some threads of a warp take the `if` and the others the `else`, the group runs *both* paths, with part of it switched off each time. So wildly branching code is slow on a GPU.

**Memory** has levels as well: registers, a small fast memory shared by a group (**shared** or **workgroup memory**), and large global memory (**VRAM**).

**Transfers.** On a PC, data travels to the graphics card over PCI Express at some 30 to 60 GB/s, far slower than either memory. Work on the GPU pays only if there is enough computation per byte sent. Machines with **unified memory** (Apple chips, phones, consoles) avoid the trip.

Ways to program one: **CUDA** (NVIDIA only, dominant in AI), HIP (AMD), OpenCL, SYCL, and compute shaders in Vulkan, Metal, DirectX and **WebGPU**.

## When to use a GPU

It fits if the work is **parallel** (thousands of independent items), **regular** (few branches), **heavy on arithmetic**, and large. It does not fit parsing, following pointers, or small tasks.

The **roofline model** gives a quick estimate. Divide the operations you do by the bytes you move (the **arithmetic intensity**). If it is low, memory bandwidth limits you, and more arithmetic units are useless. If it is high, computing limits you.

## More special than a GPU

General-purpose chips stopped getting faster for free, so specialised ones do more of the work:

- **TPUs** and **NPUs** multiply matrices for neural networks. At their heart is often a **systolic array**: a grid of multiply-add cells through which data flows in step, so that each number fetched from memory is used many times.
- **Video encoders**, encryption and image processors sit in every phone.
- **FPGAs** are reconfigurable. They are used in networks, trading and prototypes.
- **DPUs**, or SmartNICs, take network and storage work off servers.

Moving data costs far more energy than computing with it: reading a number from DRAM costs hundreds of times more than adding it. That is why all of these designs are about *keeping data close*.

## Performance words

- **FLOPS**: floating point operations per second. A laptop reaches around 10¹², a large AI chip about 10¹⁵ in low precision.
- **FMA**: fused multiply-add, a·b + c as one operation. It counts as two FLOPs.
- **HBM**: high-bandwidth memory, stacks of DRAM placed next to the chip.

Note the difference between FLOPs (an amount of work) and FLOPS (a speed). Authors mix them up.

## Jargon you can now read

| Term | Meaning |
|---|---|
| SIMD, vectorisation | One instruction on many values |
| Lane | One position in a vector |
| Intrinsics | C functions for single vector instructions |
| Kernel (GPU) | The function that runs per element |
| Warp, wavefront | Threads that move in lockstep |
| Divergence | Threads of a group that take different branches |
| VRAM, HBM | The memory of the GPU |
| TOPS, FLOPS | Trillions of operations, or floating point operations, per second |
| Memory-bound, compute-bound | Limited by moving data, or by arithmetic |
| Offloading | Giving work to another processor |

## Exercises

1. Which run well on a GPU: blurring an image, parsing JSON, checking a billion password hashes, a chess engine's tree search?
2. You add two arrays of 1 million floats on the GPU. Sending both and fetching the result happens at 30 GB/s. Does it pay?
3. Turn `if (x < 0) y = -x; else y = x * 2;` into code without a branch, for vectors.

<details><summary>Answers</summary>

1. Blurring and hashing: yes. This is why password hashes are designed to need much memory. JSON: hard, since it is sequential. Classic chess search: hard, since it is branchy and each step depends on the last. (Its neural network evaluation can run there.)
2. 12 MB at 30 GB/s takes 0.4 ms. A CPU core does the whole addition in about that time. It does not pay.
3. `mask = x < 0; y = select(mask, -x, x * 2)`. Both sides are computed.

</details>

## Going deeper

- *Programming Massively Parallel Processors*, Hwu, Kirk and El Hajj.
- "A trip through the Graphics Pipeline", Fabian Giesen (blog series).
- The Intel Intrinsics Guide, a searchable website.
