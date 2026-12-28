# IP, addressing and routing

Ethernet reaches your neighbours. The **Internet Protocol** (IP) reaches everybody. It has one job: bring a packet from one address to another, across any number of networks, as well as possible.

## Addresses

An **IPv4** address is 32 bits, written as four numbers: `192.168.1.7`. An **IPv6** address is 128 bits, in hex: `2001:db8::8a2e:370:7334`, where `::` stands for a run of zeros.

An address has two parts: which *network*, and which *machine* in it. The **prefix length** says where the border is: `192.168.1.0/24` means that the first 24 bits are the network, so 8 bits are left for 256 addresses. This notation is called **CIDR**.

```rust
fn parse(s: &str) -> u32 {
    s.split('.').fold(0, |acc, part| acc << 8 | part.parse::<u32>().unwrap())
}
fn show(ip: u32) -> String {
    ip.to_be_bytes().map(|b| b.to_string()).join(".")
}

fn main() {
    let (net, len) = ("10.20.32.0", 20);
    let mask = !0u32 << (32 - len);
    let first = parse(net) & mask;
    println!("mask {}", show(mask));
    println!("from {} to {}", show(first), show(first | !mask));
    println!("{} addresses", !mask as u64 + 1);
    for ip in ["10.20.47.9", "10.20.48.1"] {
        println!("{ip}: {}", parse(ip) & mask == first);
    }
}
```

```output
mask 255.255.240.0
from 10.20.32.0 to 10.20.47.255
4096 addresses
10.20.47.9: true
10.20.48.1: false
```

Special ranges:

| Range | Use |
|---|---|
| `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` | private; not routed on the internet |
| `127.0.0.0/8`, `::1` | this machine itself (**localhost**, loopback) |
| `169.254.0.0/16`, `fe80::/10` | link-local: only in this network. In clouds, `169.254.169.254` gives machine metadata |
| `0.0.0.0` | when listening: "on all interfaces" |

A server listening on `127.0.0.1` can only be reached from the same machine. In a container this is a frequent surprise. It has to be `0.0.0.0`.

## How a packet finds its way

Your computer first asks: is the destination in my own network (compare the prefix)? If so, find the MAC address by ARP and send it directly. If not, send it to the **default gateway**, your router.

Each router has a table of prefixes with the next hop for each. It takes the most specific match, the **longest prefix match**:

```text
destination         next hop
0.0.0.0/0           203.0.113.1      everything else (default route)
10.0.0.0/8          10.0.0.1
10.20.0.0/16        10.0.0.2         wins for 10.20.x.x
```

Routers know only the *next* step. No one knows the entire path. At each hop, the link-layer envelope is replaced and the IP addresses stay.

Each router lowers the TTL. At 0, the packet is dropped, so that packets in a routing loop do not circle for ever.

## Who fills the tables?

**Within** an organisation, routers tell each other about their links, and each computes the shortest paths:

- **OSPF** (link state): everybody knows the entire map and runs Dijkstra.
- **Distance vector** (RIP): "I can reach X in 3 steps". Bellman–Ford, distributed. Simple, but bad news travels slowly.

**Between** organisations there is **BGP** (border gateway protocol). Autonomous systems announce which prefixes they can reach, with the path of AS numbers. What counts is not the shortest way but *policy*: contracts and prices.

BGP rests on trust. In 2008, Pakistan wanted to block YouTube at home, announced a more specific prefix, and by mistake attracted YouTube's traffic from the entire world. In 2021, Facebook withdrew its own routes in a faulty change, and vanished from the internet for six hours, together with the tools needed to repair it. Signed route origins (**RPKI**) are spreading slowly.

## Getting an address: DHCP

A new device knows nothing. It shouts "is there anybody who gives out addresses?" to everyone. A **DHCP** server offers an address for a limited time (**lease**), together with the gateway and the DNS servers.

## NAT

There are 4.3 billion IPv4 addresses, and they have run out. So your home has *one* public address, and private ones inside. The router rewrites the packets: **network address translation**.

```text
inside                     router's table                         outside
192.168.1.7:51000   <->   198.51.100.4:62001   <->   93.184.216.34:443
192.168.1.9:51000   <->   198.51.100.4:62002   <->   93.184.216.34:443
```

It distinguishes the connections by port numbers. Consequence: from outside, nobody can *begin* a connection to you, since there is no entry in the table. This breaks the end-to-end principle and makes direct connections between users difficult. The chapter on middleboxes shows the ways round it.

## IPv6

128 bits: \\( 3.4 \times 10^{38} \\) addresses. Every home gets at least \\( 2^{64} \\) of them, without NAT. The header is simpler. It has been "coming soon" since 1998, and today carries around half of the traffic to large sites. The change is slow because both have to run side by side (**dual stack**). Clients try both and take what answers first (**Happy Eyeballs**).

Your programs should support both. Do not store addresses in 32-bit fields or parse them with your own regex.

## Fragmentation and MTU

If a packet is too large for a link, IPv4 could cut it up. This proved troublesome, so today the sender finds the smallest MTU on the path, by means of error messages (**path MTU discovery**). If a firewall blocks these messages, you get a mysterious error: small requests work, and large ones hang. Tunnels and VPNs, which shrink the available size, are the typical place.

**ICMP** carries such messages, and `ping`. Do not block it completely.

## One address, several places

**Anycast**: many locations announce the *same* address, and BGP leads each user to one nearby. DNS servers such as `1.1.1.1` and CDNs work like this.

**Multicast**: one packet to a group of subscribers. Useful within a network (finding printers, IPTV), and practically unavailable on the public internet.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Subnet, CIDR | A range of addresses with a common prefix; its notation |
| Default gateway | The router for everything that is not local |
| Routing table, next hop | Where to send which prefix |
| BGP, AS path | Routing between operators |
| Route leak, hijack | Wrong announcements by mistake, or on purpose |
| NAT, CGNAT | Address translation; the same at the operator |
| DHCP lease | A borrowed address |
| Anycast | The same address in many places |
| Dual stack | IPv4 and IPv6 side by side |

## Exercises

1. How many addresses does a `/26` have? Divide `10.0.0.0/24` into four equal parts.
2. Which route does `10.20.5.5` take in the table above, and which one `10.99.1.1`?
3. You start a server in a container on `127.0.0.1:8080`, publish the port, and cannot reach it. Why?
4. Two companies merge, and both use `10.0.0.0/8`. What is the problem?

<details><summary>Answers</summary>

1. 64. `10.0.0.0/26`, `.64/26`, `.128/26`, `.192/26`.
2. 10.0.0.2 (the /16 is more specific), and 10.0.0.1.
3. Inside the container, 127.0.0.1 is the container itself, and packets from outside arrive at another interface. Listen on 0.0.0.0.
4. The same addresses exist twice, so routing between the two is ambiguous. They need renumbering or NAT in between. So choose random private ranges.

</details>

## Going deeper

- *Computer Networking: A Top-Down Approach*, chapters 4 and 5.
- "How does the Internet work?", and the Cloudflare blog's reports on BGP incidents.
