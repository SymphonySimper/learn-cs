# High-performance computing

Weather, climate, crashes, galaxies, medicines, and now AI: calculations that a single computer won't manage in a lifetime. The fastest machines reach more than \\( 10^{18} \\) calculations per second (**exascale**).

## The machine

Thousands of **nodes**, each with CPUs and 4–8 GPUs, joined by a special network (InfiniBand, Slingshot; about 1 µs) and a parallel file system (Lustre). Nobody logs in and starts something: you submit a **job** to a queue (Slurm), "200 nodes for 6 hours".

## Two laws

**Amdahl**: fixed problem. If 5% can't be parallelised, 20 times is the limit, even with a million cores.

**Gustafson**: with more computers, one calculates *larger* problems. Then the parallel share grows, and it's worthwhile after all.

- **Strong scaling**: same problem, more nodes: time should fall.
- **Weak scaling**: same problem *per node*: time should stay the same.

## Three levels at the same time

1. **SIMD** within the core.
2. **Threads** within the node: **OpenMP**, one line before the loop: `#pragma omp parallel for`.
3. **Messages** between nodes: **MPI**. No shared memory, everything is sent explicitly.

Plus the GPUs: CUDA, HIP, SYCL, Kokkos.

## The basic pattern: domain decomposition

Cut space into blocks, one for each node. Each calculates its own. At the edges it needs the values of its neighbours: so exchange a strip before each step (**halo exchange**).

```rust
use std::sync::mpsc::{channel, Receiver, Sender};
use std::thread;

const N: usize = 64;                                             // cells of a metal rod
const STEPS: usize = 500;

fn start(i: usize) -> f64 { if i == N / 2 { 1000.0 } else { 0.0 } }

type Link = (Sender<f64>, Receiver<f64>);
/// One "node": knows only its own piece and exchanges edges with the neighbours. Like an MPI rank.
fn node(from: usize, len: usize, left: Option<Link>, right: Option<Link>) -> Vec<f64> {
    let mut u: Vec<f64> = (0..len + 2).map(|i| if i == 0 || i == len + 1 { 0.0 } else { start(from + i - 1) }).collect();
    for _ in 0..STEPS {
        if let Some((tx, _)) = &left { tx.send(u[1]).unwrap(); }               // first everyone sends …
        if let Some((tx, _)) = &right { tx.send(u[len]).unwrap(); }
        u[0] = left.as_ref().map_or(0.0, |(_, rx)| rx.recv().unwrap());        // … then everyone receives
        u[len + 1] = right.as_ref().map_or(0.0, |(_, rx)| rx.recv().unwrap());
        let new: Vec<f64> = u.windows(3).map(|w| w[1] + 0.25 * (w[0] - 2.0 * w[1] + w[2])).collect();
        u[1..=len].copy_from_slice(&new);
    }
    u[1..=len].to_vec()
}

fn main() {
    let alone = node(0, N, None, None);
    for nodes in [2, 4, 8] {
        let len = N / nodes;
        let mut left = None;
        let mut handles = vec![];
        for r in 0..nodes {
            let (right, next) = if r + 1 < nodes {
                let ((a, b), (c, d)) = (channel(), channel());
                (Some((a, d)), Some((c, b)))
            } else { (None, None) };
            let l = std::mem::replace(&mut left, next);
            handles.push(thread::spawn(move || node(r * len, len, l, right)));
        }
        let together: Vec<f64> = handles.into_iter().flat_map(|h| h.join().unwrap()).collect();
        println!("{nodes} nodes: {} messages, identical to one: {}", 2 * (nodes - 1) * STEPS, together == alone);
    }
    println!("{}", alone.iter().map(|v| ['.', ':', '+', '#'][((v / 9.0) as usize).min(3)]).collect::<String>());
}
```

```output
2 nodes: 1000 messages, identical to one: true
4 nodes: 3000 messages, identical to one: true
8 nodes: 7000 messages, identical to one: true
..........::::::::::+++++++++++++++++++++++++:::::::::..........
```

Why it scales: calculation grows with the *volume*, communication with the *surface*. Large blocks are efficient, small ones only talk.

(If all *received* first, all would wait for ever: a deadlock. The classic beginner's mistake in MPI.)

**Collective operations**: *broadcast* (one to all), *reduce* (sum of all), *all-reduce* (sum, everyone gets it), as trees or rings. All-reduce is also the heart of distributed training in AI.

## The problem is moving data

Calculating is practically free. Fetching two numbers from memory costs about 100 times as much energy as multiplying them. Algorithms are therefore built **communication-avoiding**: calculate something twice rather than fetching it once.

**Roofline model**: a program is limited either by arithmetic or by memory bandwidth, depending on how many calculations it does per byte.

Matrix multiplication does O(n³) calculations on O(n²) data: ideal. That's why the ranking of supercomputers (TOP500) measures it, and why real applications often reach only a few percent of this value.

## Further kinds

- **Embarrassingly parallel**: 10,000 independent simulations. Rent cheap computers, done.
- **MapReduce / Spark**: for data rather than calculations.
- **N-body**: every one with every one, O(n²) → **Barnes–Hut** and FMM: treat distant groups as one point. This takes O(n log n) or even O(n).
- **Monte Carlo**: random paths, simple to parallelise, error falls with \\( 1/\sqrt n \\).

## Other kinds of hardware

Moving data costs more energy than calculating. Several attempts begin there:

- **Computing in memory**: the weights of a network are conductances in a grid. Apply voltages, and the currents add up by themselves: a matrix product in one step, by Ohm's and Kirchhoff's laws. Analogue, so inexact, and the converters eat much of the saving.
- **Neuromorphic** (Intel Loihi, SpiNNaker): neurons send short pulses only if something happens (**spikes**). Very economical for sparse signals. So far there's no training method as good as the usual one.
- **Photonic**: uses light instead of current. It is already standard for *transmitting* between chips and racks. For calculating, it is still research.
- **Wafer scale** (Cerebras): one chip as large as a plate, so that data never leave it.

Be careful with announcements: "1000 times more efficient" often refers to the calculation alone, without converters, memory and software.

## Practice

- **Use libraries**: BLAS, LAPACK, FFTW, PETSc. Hundreds of person-years are in them. NumPy uses them too.
- **Checkpoints**, since with 10,000 nodes something breaks every few hours.
- **Reproducibility**: floating-point addition isn't associative, so different numbers of nodes give slightly different sums.
- **Fortran** is alive: arrays without aliasing are easy to optimise. **Julia** and **Chapel** are newer languages, and Python is used to connect programs.
- Energy: 20–30 megawatts, a small town.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Node, rank | Computer; numbered process |
| FLOPS, exascale | Calculations per second; 10¹⁸ |
| Halo, ghost cells | Copied edge of the neighbour |
| Strong / weak scaling | Same problem / same per node |
| Load balancing | Everyone the same amount of work |
| Interconnect, RDMA | Network; access to foreign memory without its CPU |
| Collective | Operation of all together |
| Stencil | Cell from its neighbours |
| Speed-up, efficiency | T₁/Tₙ; divided by n |
| Neuromorphic, spike | Modelled on nerves; short pulse |
| In-memory computing | Calculating where the data lie |

## Exercises

1. A 3D grid of 1000³ on 1000 nodes. How many cells per node, how many edge cells?
2. A program needs 100 s, of which 4 s can't be parallelised. Time with 24 cores? With infinitely many?
3. Why does the ring for all-reduce with n nodes send only about 2× the data per node, no matter how large n is?

<details><summary>Answers</summary>

1. 100³ = 1 million; 6 × 100² = 60,000.
2. 4 + 96/24 = 8 s; 4 s.
3. The data are divided into n pieces; each node passes on 2(n−1) pieces of size 1/n.

</details>

## Going deeper

- *Introduction to High Performance Computing for Scientists and Engineers*, Hager and Wellein.
- Victor Eijkhout's books on HPC and MPI/OpenMP. Free online.
- "Communication lower bounds and optimal algorithms", Demmel et al.
