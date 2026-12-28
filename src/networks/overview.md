# How networks work: layers and packets

The internet connects billions of machines of all kinds, owned by tens of thousands of organisations that do not trust each other. It has no centre. It has grown by a factor of a million without being rebuilt. That works because of a few design decisions, and this chapter is about them.

## Packets, not circuits

The old telephone network reserved a line for each call, from end to end. That is **circuit switching**: reliable and wasteful, since most of a conversation is silence.

The internet cuts data into **packets** of up to about 1500 bytes. Each carries the address of its destination and finds its own way, sharing every wire with the packets of others. This is **packet switching**. Links are used well, and if one breaks, packets take another path. The price: packets can be lost, delayed, duplicated, or arrive out of order.

## Layers

No single program could handle everything from voltages to web pages. So the work is divided in layers. Each uses the one below and serves the one above.

| Layer | Job | Examples | Unit |
|---|---|---|---|
| Application | What the programs say | HTTP, DNS, SMTP, SSH | message |
| Transport | Program to program, perhaps reliably | TCP, UDP, QUIC | segment, datagram |
| Network (internet) | Machine to machine, across networks | IP | packet |
| Link | One hop, to the next device | Ethernet, Wi-Fi | frame |
| Physical | Bits as signals | copper, glass, radio | bit |

The older **OSI model** has seven layers. In conversation you meet its numbers: "layer 2" is link, "layer 3" is IP, "layer 4" is TCP and UDP, and "layer 7" is the application.

## Encapsulation

Each layer puts its own **header** in front of what it gets from above, like envelopes within envelopes:

```text
[ Ethernet | IP | TCP | GET /index.html ... ]
    14       20    20      your data            bytes
```

A router opens only the outer envelopes: it reads the IP header and does not care about the rest. So the layers can change independently of each other. Wi-Fi was added without changing the web, and the web without changing the cables.

## The end-to-end principle

Should the network itself guarantee that nothing is lost? The designers said no. The ends have to check anyway (a router can fail after confirming), so put the intelligence *there*, and keep the middle simple: "best effort", nothing more.

This **end-to-end principle** is why anybody could invent new applications without asking the operators for permission.

IP is the **narrow waist** of the hourglass: many applications above, many technologies below, and one simple protocol in the middle that everybody speaks.

## Four kinds of delay

When a packet travels:

- **Propagation**: distance / speed. In glass, light covers about 200,000 km per second. London to New York and back takes at least 56 ms, and nothing you program can change that.
- **Transmission**: the time is size / bandwidth. Pushing 1500 bytes onto a line of 100 Mbit/s takes 0.12 ms.
- **Queueing**: waiting in routers behind other packets. This is the part that varies.
- **Processing**: microseconds.

**Bandwidth** and **latency** are different things. Bandwidth is how many lanes a motorway has, and latency how long the journey takes. You can buy more bandwidth. Latency has a floor made of physics.

```rust
fn time_ms(bytes: f64, mbit_per_s: f64, rtt_ms: f64, round_trips: f64) -> f64 {
    bytes * 8.0 / (mbit_per_s * 1e6) * 1e3 + round_trips * rtt_ms
}

fn main() {
    println!("{:<28}{:>10}{:>10}", "", "50 KB", "50 MB");
    for (name, mbit, rtt) in [("100 Mbit/s, 100 ms away", 100.0, 100.0),
                              ("1000 Mbit/s, 100 ms away", 1000.0, 100.0),
                              ("100 Mbit/s, 10 ms away", 100.0, 10.0)] {
        // connection, encryption, request: three round trips
        println!("{:<28}{:>7.0} ms{:>7.0} ms", name,
                 time_ms(50e3, mbit, rtt, 3.0), time_ms(50e6, mbit, rtt, 3.0));
    }
}
```

```output
                                 50 KB     50 MB
100 Mbit/s, 100 ms away         304 ms   4300 ms
1000 Mbit/s, 100 ms away        300 ms    700 ms
100 Mbit/s, 10 ms away           34 ms   4030 ms
```

For small things, ten times the bandwidth helps nearly nothing, and being closer helps a lot. That is why **CDNs** put copies of websites near the users, and why protocols fight to save **round trips** (RTT, round-trip time).

How much data is on its way at any moment? It is bandwidth × delay, and is called the **bandwidth-delay product**. At 1 Gbit/s and 100 ms, that is 12.5 MB in flight. It will be important for TCP.

## Who runs the internet?

It is a network of networks. Each large operator is an **autonomous system** (AS) with a number. They exchange traffic by contract (**transit**: you pay) or for mutual benefit (**peering**), often at **internet exchange points**. Under the oceans lie several hundred glass cables that carry nearly all of the traffic between continents.

Standards are written by the **IETF**, in documents called **RFC** ("request for comments"). They are free, and the good ones are quite readable.

## Look for yourself

```bash
ping -c 3 example.org
```

```bash
traceroute example.org
```

`traceroute` uses a trick. Each packet has a counter, the **TTL** (time to live), that every router lowers by one. At zero, the router discards it and reports back. Send packets with TTL 1, 2, 3 …, and each router along the way introduces itself.

**Wireshark** shows every packet with all of its layers. One hour with it teaches more than three chapters.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Protocol | Rules for messages: format, order, reactions |
| Packet, frame, segment | Units at layers 3, 2 and 4 |
| Header, payload | The envelope and the contents |
| Best effort | No promises |
| RTT | Round-trip time |
| Bandwidth-delay product | Data in flight |
| Hop | One step between devices |
| L4, L7 | Transport layer, application layer |
| AS, peering, transit | An operator's network; exchange; paid carriage |
| Middlebox | A device in the middle that does more than forward |

## Exercises

1. A page needs 30 files one after another, each one round trip, over an 80 ms RTT. How long does the waiting alone take? Name three ways to shorten it.
2. What is the share of headers in a TCP packet with 1 byte of data, over Ethernet?
3. Why can an operator see *which* server you talk to although the contents are encrypted?
4. Run `traceroute` to a server on another continent. Where is the big jump in time?

<details><summary>Answers</summary>

1. 2.4 seconds. Ask in parallel, bundle the files, move the server closer, use a cache.
2. 54 of 55 bytes. So small writes should be collected.
3. Encryption starts above the transport layer. IP addresses and ports must be readable for the network to work.
4. At the ocean cable. Names of routers often contain airport codes.

</details>

## Going deeper

- *Computer Networking: A Top-Down Approach*, Kurose and Ross.
- *High Performance Browser Networking*, Ilya Grigorik. Free online, very practical.
- "End-to-End Arguments in System Design", Saltzer, Reed and Clark (paper).
