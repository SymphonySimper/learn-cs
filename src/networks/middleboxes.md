# Proxies, NAT, VPNs and firewalls

In the textbook, routers only forward packets. In reality, the path is full of devices that look, filter, rewrite and answer in place of others. This chapter sorts them.

## Forward and reverse proxy

A **proxy** speaks on behalf of another.

- A **forward proxy** stands in front of *clients*: a company network, a filter, an anonymiser. The server sees the proxy.
- A **reverse proxy** stands in front of *servers*: nginx, HAProxy, Envoy, Caddy, Cloudflare. The client believes the proxy is the server.

What a reverse proxy does: end TLS, distribute load, cache, compress, limit request rates, route `/api` to one service and `/` to another, and shield slow clients from the application.

Since the application now sees only the proxy's address, the proxy passes the real one on in `X-Forwarded-For` (or the PROXY protocol). Anyone can *send* that header. So trust it only if it comes from your own proxy.

## Load balancers

| | Layer 4 | Layer 7 |
|---|---|---|
| Sees | addresses and ports | whole HTTP requests |
| Can | forward connections, very fast | route by path and header, retry, end TLS |
| Weakness | one long connection stays on one server | more work |

An important trap: HTTP/2 and gRPC use a single long connection. At layer 4, *all* requests of a client land on one server. You need layer 7, or balancing in the client.

How to choose a server: in turn (**round robin**); the one with the fewest open requests (**least connections**); or the better one out of **two random ones**. The last is astonishingly good:

```rust
fn main() {
    let (servers, requests) = (100, 100_000);
    let mut seed = 1u64;
    let mut random = move || {                    // xorshift
        seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
        (seed % servers) as usize
    };
    let mut one = vec![0; servers as usize];
    let mut two = vec![0; servers as usize];
    for _ in 0..requests {
        one[random()] += 1;
        let (a, b) = (random(), random());
        let emptier = if two[a] <= two[b] { a } else { b };
        two[emptier] += 1;
    }
    println!("average {}", requests / servers);
    println!("random:           fullest server {}", one.iter().max().unwrap());
    println!("better of two:    fullest server {}", two.iter().max().unwrap());
}
```

```output
average 1000
random:           fullest server 1067
better of two:    fullest server 1002
```

"Always the least loaded one" sounds better, but if several balancers have the same slightly outdated numbers, all of them storm the same server.

**Health checks** take dead servers out of rotation. Careful: if the check also tests the shared database and that is slow for a moment, *all* servers are taken out at once.

## Firewalls

A **firewall** lets through what the rules allow. A **stateful** one remembers connections: answers to your own requests may come in, and everything else not. A good rule is "deny everything, and open single things".

A **WAF** (web application firewall) searches HTTP requests for patterns of attacks. It is a safety net and does not replace correct code.

The old model, "hard shell, soft core", trusts everybody inside. If one computer inside is taken over, all is open. **Zero trust** says: check identity and permission at *every* access, wherever it comes from.

## Through the NAT

Alice and Bob both sit behind a NAT and want to talk directly. Neither can be reached.

1. Both ask a public **STUN** server: "What address do you see me coming from?"
2. They exchange these addresses through some server that both know.
3. Both send to each other *at the same time*. Each outgoing packet creates an entry in the sender's own NAT, and the other's packet then fits: **UDP hole punching**.
4. If that fails (strict NATs that use a new port for each destination), a **TURN** server passes everything on.

**ICE** is the procedure that tries out all of this. Video calls in the browser, games and tools such as Tailscale use it.

## VPN

A **VPN** (virtual private network) packs whole packets, encrypted, into other packets:

```text
[ IP to VPN server | UDP | encrypted [ IP to 10.1.2.3 | TCP | data ] ]
```

A virtual network card takes the packets, the program encrypts them, and the other side unpacks them and puts them into its network. **WireGuard** does this in about 4000 lines of kernel code. IPsec and OpenVPN are older and much larger.

What it is good for: into the company network from outside, connecting two sites, protection in an untrusted Wi-Fi. What it is not: anonymity. You shift the trust from your operator to the VPN provider, who now sees what the operator saw.

**Tor** goes through three relays, with a layer of encryption for each (**onion routing**). The first knows who you are, the last where you want to go, and none knows both. Anyone who can watch both ends can still compare timing.

An **SSH tunnel** is the small solution for everyday use:

```bash
ssh -L 5433:db.internal:5432 user@bastion.example
```

Now `localhost:5433` leads to the inner database.

## CDN

A **content delivery network** is a reverse proxy in hundreds of cities. Users reach the nearest one by anycast or GeoDNS. It caches files, ends TCP and TLS close to the user, and holds warm connections to the origin. So even content that cannot be cached gets faster. It also absorbs **DDoS** attacks, simply because it has more bandwidth than the attacker.

## Ossification

Middleboxes know the protocols of yesterday, and discard what they do not recognise. So a new transport protocol beside TCP and UDP does not get through, and even new options in TCP often fail. This **ossification** is the reason why QUIC runs over UDP and encrypts almost everything, even its own control data. What a middlebox cannot read, it cannot freeze.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Reverse proxy, ingress | Entrance in front of servers; the same in Kubernetes |
| Sticky session | The same client always to the same server |
| Health check, draining | Is it alive? Letting it finish before shutdown |
| DMZ, bastion, jump host | Outer zone; the one guarded entrance |
| Egress, ingress | Outgoing, incoming traffic |
| STUN, TURN, ICE | Finding one's address; relay; the procedure |
| Tunnel, overlay network | Packets inside packets; a network built from that |
| Split tunnel | Only certain destinations go through the VPN |
| Service mesh, sidecar | A proxy beside every service |

## Exercises

1. Your service bans attackers by IP address, and suddenly bans everybody. What happened?
2. Why does TCP inside a TCP-based VPN run badly on a line with losses?
3. Two containers on different machines have the addresses 10.244.1.5 and 10.244.2.7. The physical network does not know them. How can they talk?

<details><summary>Answers</summary>

1. A reverse proxy was put in front, and all requests now come from its address. Use the forwarded address, but only from the trusted proxy.
2. Both layers detect the loss and both send again. The inner timeouts pile up on the outer ones. So VPNs use UDP.
3. By an overlay (VXLAN, WireGuard): the packets are packed into packets between the machines.

</details>

## Going deeper

- "How NAT traversal works", Tailscale blog: the best text on the subject.
- "Introduction to modern network load balancing and proxying", Matt Klein.
- The WireGuard paper, Jason Donenfeld. Short and elegant.
