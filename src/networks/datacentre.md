# Data centre networks and SDN

A search query touches thousands of machines within milliseconds. Behind that is a network quite unlike the internet: short distances, one owner, gigantic amounts of data. This chapter shows how it is built, and how clouds make "your own network" out of it.

## Traffic goes sideways

In an ordinary office, traffic goes in and out (**north–south**). In a data centre, over three quarters stays inside, from server to server (**east–west**): storage, databases, MapReduce, training of models.

The old design was a tree with ever larger and more expensive switches towards the top. The top was the bottleneck.

## Leaf and spine

```text
   spine 1      spine 2      spine 3      spine 4
      |  \   /  |  \   /  ... every leaf connected to every spine
   leaf 1       leaf 2       leaf 3       leaf 4      (top of rack)
   |||||||      |||||||      |||||||      |||||||
   servers      servers      servers      servers
```

Each server reaches every other in the same number of hops. Do you need more capacity? Add another spine. All switches are cheap and of the same kind. The idea is from the telephone network (Charles **Clos**, 1953).

**Bisection bandwidth**: cut the network into two halves, and count what fits through the cut. If all servers together can send at full speed, the network is **non-blocking**. If the uplinks are thinner, it is **oversubscribed**, say 3:1.

## Many equal paths

Between two servers there are many equally short paths. **ECMP** (equal-cost multipath) chooses one by a hash over addresses and ports. So all packets of a connection take the same path and stay in order.

The weakness: two large flows (**elephants**) can land on the same line by chance, while others are empty. How likely is that?

```rust
fn main() {
    let paths = 16;
    let mut all_different = 1.0;
    for flows in 1..=8 {
        all_different *= (paths - flows + 1) as f64 / paths as f64;
        println!("{flows} large flows on {paths} paths: {:>3.0}% chance of a collision",
                 100.0 * (1.0 - all_different));
    }
}
```

```output
1 large flows on 16 paths:   0% chance of a collision
2 large flows on 16 paths:   6% chance of a collision
3 large flows on 16 paths:  18% chance of a collision
4 large flows on 16 paths:  33% chance of a collision
5 large flows on 16 paths:  50% chance of a collision
6 large flows on 16 paths:  66% chance of a collision
7 large flows on 16 paths:  79% chance of a collision
8 large flows on 16 paths:  88% chance of a collision
```

This is the birthday paradox again. Networks for training models, where a few enormous flows run at the same time, therefore spread even single *packets* over all paths, and sort them at the receiver.

## Problems of short distances

The RTT is 10 to 100 µs, instead of 100 ms. That turns some things around.

- **Incast**: a server asks 500 others, and all answer at the same moment. The buffer of the last switch overflows. A timeout of 200 ms at an RTT of 50 µs is an eternity. Remedies: fine timers, ECN marks (DCTCP), a small random offset.
- **Tail latency**: if a request asks 100 servers and waits for all, the *slowest* decides. If each has a 1% chance of being slow, then 63% of all requests are slow. Remedy: send a second request to another copy if the first is late (**hedged requests**).

**RDMA**: the network card writes straight into the memory of another computer, without its CPU noticing. This takes 1–2 µs instead of 20–50. It runs over InfiniBand or over Ethernet (**RoCE**), and is standard in supercomputers and in GPU clusters.

## Software-defined networking

Traditionally each switch thinks for itself, and is configured on its own. **SDN** separates:

- **Data plane**: forward packets, in hardware, in nanoseconds.
- **Control plane**: decide which way they go, in software, in a central place that knows the entire network.

Google runs its lines between data centres like that. It loads them to nearly 100%, where 30–40% was usual. This works because one program sees everything and plans the flows (max flow, from the graph chapter).

The separation into data plane and control plane is found all over systems design: Kubernetes, service meshes, storage. The rule that goes with it: **if the control plane fails, the data plane must go on with the last known state.**

## Your private cloud network

You click "create VPC" and get `10.0.0.0/16` for yourself. So do 100,000 other customers, with the same addresses, on the same hardware.

The trick is an **overlay**: the host packs each packet of your virtual machine into another one, with a customer number:

```text
[ host A -> host B | customer 7731 | [ 10.0.1.5 -> 10.0.2.9 | data ] ]
```

The physical network only sees packets between hosts. A central directory knows on which host `10.0.2.9` of customer 7731 is running. **VXLAN** and **Geneve** are formats for this. Security groups (firewall rules) are checked on the host, at each virtual card.

This work is often done by a special network card with its own processor (**SmartNIC**, DPU), so that the CPU belongs to the customer entirely.

## Between data centres

- **Region**: a geographical area. **Availability zone**: an independent location within it, with its own power and cooling, 1–2 ms away from the others.
- Within a zone 0.1–0.5 ms, between zones about 1 ms, Europe to America 80 ms.
- Traffic within a zone is usually free, between zones it costs, and **egress** to the internet costs most. Some architectures are shaped by this price more than by technology.

## Programming inside the kernel

**eBPF** lets you load small, verified programs into the Linux kernel: filter packets as soon as they arrive (**XDP**), distribute load, observe connections. Cilium builds networks for Kubernetes that way, and Cloudflare fends off attacks with it.

## Jargon you can now read

| Term | Meaning |
|---|---|
| ToR | Top-of-rack switch |
| Leaf–spine, Clos, fat tree | Networks with many equal paths |
| Oversubscription | More demand possible than capacity |
| ECMP | Distributing flows over equal paths |
| Incast | Many answer one at the same time |
| RDMA, RoCE, InfiniBand | Direct access to remote memory; networks for it |
| Control plane / data plane | Decides / does |
| VPC, security group | Virtual private network; firewall rules per machine |
| Overlay / underlay | The virtual / the physical network |
| AZ | Availability zone |

## Exercises

1. 40 servers with 25 Gbit/s each hang on a leaf that has 4 uplinks of 100 Gbit/s. What is the oversubscription?
2. A request asks 20 servers, and each is slow in 2% of the cases. How many requests are slow?
3. Why does ECMP not simply send each packet on the emptiest path?
4. The directory of your overlay network fails. What should happen to existing connections?

<details><summary>Answers</summary>

1. 1000 : 400 = 2.5 : 1.
2. 1 − 0.98²⁰ ≈ 33%.
3. Packets would overtake each other. TCP would take that for loss. Besides, a switch does not know how full the way is further on.
4. They should continue: each host has the known entries stored. Only new connections to unknown destinations fail.

</details>

## Going deeper

- *Computer Networks: A Systems Approach*, Peterson and Davie. Free online.
- "Jupiter Rising", Google (paper): ten years of building data centre networks.
- "The Tail at Scale", Dean and Barroso (paper).
