# DNS

People remember names, and machines need addresses. The **domain name system** translates. It is one of the largest distributed databases in the world, it has worked since 1983, and there is a saying among operators: "It's not DNS. There's no way it's DNS. It was DNS."

## A tree of responsibility

Names are read from right to left:

```text
                    . (root)
         /          |           \
       com         org           in
        |           |
     example     wikipedia
      /   \         |
    www   api       en
```

No one holds everything. The root servers know who is responsible for `com`. Those for `com` know who is responsible for `example.com`. And the **authoritative** servers of `example.com` know its records. Each part that someone administers is a **zone**. Responsibility is **delegated** downwards.

## A lookup

```text
your program -> resolver in the OS -> recursive resolver (operator, 1.1.1.1, 8.8.8.8)
                                          |-> root:         "ask the servers of org"
                                          |-> org:          "ask ns1.example.org"
                                          |-> ns1.example:  "93.184.216.34, valid for 300 s"
```

The **recursive resolver** does the walking and remembers all answers for as long as their **TTL** (time to live) says. So most questions are answered at once, and the root sees only a small fraction.

```bash
dig +trace example.org
```

shows each step. `dig example.org A +short` gives only the address.

## Record types

| Type | Contents |
|---|---|
| A, AAAA | IPv4, IPv6 address |
| CNAME | "see that other name" |
| MX | mail servers, with priority |
| NS | the servers responsible for a zone |
| TXT | any text: proof of ownership, mail rules |
| SRV | host *and* port of a service |
| HTTPS, SVCB | address together with connection parameters |
| PTR | from address back to name |
| SOA, CAA | data about the zone; which authorities may issue certificates |

A CNAME may not stand beside other records of the same name. Since the bare domain (`example.com`, the **apex**) always has NS and SOA records, it cannot be a CNAME. Providers offer their own substitutes, called ALIAS or "CNAME flattening".

## Caching and its consequences

"Changes in DNS need up to 48 hours" is a half-truth. Nothing "propagates". Caches everywhere expire, each at its own time. So **lower the TTL a day before a move**, move, and raise it again.

Mistakes are cached as well: a name that did not exist when you asked first is remembered as missing (**negative caching**), for as long as the SOA record says.

And there are caches in the browser, the operating system, the resolver, and some programs that look up a name once at the start and never again.

## Here is a query

DNS usually uses one UDP packet in each direction. The format is simple enough to build by hand:

```rust
fn query(id: u16, name: &str) -> Vec<u8> {
    let mut q = vec![];
    q.extend(id.to_be_bytes());
    q.extend([0x01, 0x00]);                 // flags: please do the recursion
    q.extend([0, 1, 0, 0, 0, 0, 0, 0]);     // one question, nothing else
    for label in name.split('.') {
        q.push(label.len() as u8);          // 3www7example3org0
        q.extend(label.bytes());
    }
    q.push(0);
    q.extend([0, 1, 0, 1]);                 // type A, class internet
    q
}

/// The first A record in a reply, very trusting.
fn first_address(reply: &[u8], question_len: usize) -> Option<[u8; 4]> {
    let answers = u16::from_be_bytes([reply[6], reply[7]]);
    let a = reply.get(question_len..)?;     // name(2) type(2) class(2) ttl(4) len(2) data
    if answers == 0 || a[2..4] != [0, 1] { return None; }
    a.get(12..16)?.try_into().ok()
}

fn main() {
    let q = query(0x1234, "example.org");
    println!("{} bytes: {:02x?}", q.len(), &q[12..]);
    // To ask for real: UdpSocket::bind("0.0.0.0:0")?.send_to(&q, "1.1.1.1:53")?
    let mut reply = q.clone();                                    // a reply as a server sends it
    reply[2] = 0x81; reply[3] = 0x80; reply[7] = 1;
    reply.extend([0xc0, 0x0c, 0, 1, 0, 1, 0, 0, 1, 44, 0, 4, 93, 184, 216, 34]);
    println!("{:?}", first_address(&reply, q.len()));
}
```

```output
29 bytes: [07, 65, 78, 61, 6d, 70, 6c, 65, 03, 6f, 72, 67, 00, 00, 01, 00, 01]
Some([93, 184, 216, 34])
```

The `c0 0c` in the reply is compression: "the name is at position 12".

## Security

Classic DNS is neither encrypted nor signed.

- **Spoofing, cache poisoning**: a false answer that arrives first is believed, and cached for everyone (Dan Kaminsky's attack, 2008). Random ports and IDs make it hard.
- **DNSSEC** signs records along a chain from the root. It protects against forgery, not against reading along. It is not widespread.
- **DNS over HTTPS** (DoH) and **over TLS** (DoT) encrypt the way to the resolver. Your operator no longer sees your questions. The resolver still does.
- **Amplification attacks**: small question with a forged sender, large answer to the victim. This goes for all UDP services that answer more than they are asked.
- **Dangling records**: a CNAME that points to a cloud service you have given up. Somebody else can claim it, and speaks under your name (**subdomain takeover**).

E-mail depends on DNS: **SPF** (which servers may send), **DKIM** (signature), **DMARC** (what to do if it does not fit).

## More than names

- **Load balancing**: several addresses, or different ones by region (**GeoDNS**).
- **Failover**: change the record if a location is down. Limited by the TTL.
- **Service discovery** in clusters. In Kubernetes, `orders.shop.svc.cluster.local` leads to the service.
- **mDNS**: names in the local network without a server, ending in `.local`.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Authoritative / recursive | Holds the truth / looks it up for you |
| Zone, delegation | A part with one administrator; passing on responsibility |
| TTL | How long an answer may be cached |
| Apex, root domain | The bare domain |
| Registrar, registry | Where you buy the name; who runs the ending |
| FQDN | The complete name, strictly with a dot at the end |
| NXDOMAIN, SERVFAIL | Does not exist; the server has a problem |
| Glue record | The address of a name server that lies within its own zone |
| Split horizon | Different answers inside and outside |

## Exercises

1. Your site moves to a new server on Monday. What do you do on Friday, on Monday, and a week later?
2. The name servers of `example.com` are called `ns1.example.com`. How can anyone find them?
3. A program resolves a name at the start and runs for months. What happens during a failover?
4. How many servers are asked, at the least and at the most, when you open `www.example.org`?

<details><summary>Answers</summary>

1. Friday: lower the TTL to, say, 60 s, and wait longer than the old TTL. Monday: change the record, and keep the old server running. After a week: raise the TTL, and switch off the old one when it gets no more requests.
2. The servers of `com` also supply the addresses: glue records.
3. It goes on using the old address. Resolve again for new connections, and close long-lived ones from time to time.
4. None, if it is cached locally. Otherwise the resolver, root, org, and the zone's own, and more if a CNAME points elsewhere.

</details>

## Going deeper

- *DNS and BIND*, Liu and Albitz.
- "Implement DNS in a weekend", Julia Evans (website).
- howdns.works, a comic.
