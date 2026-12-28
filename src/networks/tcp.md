# UDP and TCP

IP brings packets to a *machine*, perhaps. Programs want a connection to another *program*, on which everything arrives, once, and in order. The transport layer closes this gap.

## Ports

A machine runs many programs, so each gets a number, the **port** (0–65535). A connection is identified by four values: source address, source port, destination address, destination port. So a server can have thousands of connections on its port 443.

Ports below 1024 are for well-known services: 22 SSH, 53 DNS, 80 HTTP, 443 HTTPS. Clients get a random high one (**ephemeral port**).

"Address already in use" means that another program is listening there.

## UDP

**UDP** adds ports and a checksum to IP, and nothing else. There is no connection, no guarantee and no order. The header has only 8 bytes.

It fits if old data is worthless (voice, games: better the next position than the previous one again), for single questions (DNS), and as a base for building your own protocol (QUIC).

## TCP: the problem

Build a reliable stream of bytes on a network that loses, delays, duplicates and shuffles.

**Numbering.** Each byte has a **sequence number**. The receiver can sort, and throw away duplicates.

**Acknowledgements.** The receiver reports the next byte it is waiting for: "ACK 5001" means "I have everything before 5001".

**Repeating.** If no ACK comes in time, send again. The timeout adapts to the measured RTT. Three ACKs with the same number show that something is missing but later data is arriving, so it is sent again at once (**fast retransmit**).

**Window.** If you waited for an ACK after each packet, one packet per RTT would be the limit: at 100 ms, 15 KB per second. So a whole **window** of data is in flight at a time.

The receiver announces how much room its buffer has (**flow control**), so that a fast sender does not drown a slow receiver. If the program does not read, the window goes to zero and the sender stops. This is backpressure across the ocean.

A simulation of a sender with a window, on a network that loses packets:

```rust
use std::collections::BTreeMap;

fn main() {
    let data: Vec<char> = "RELIABLE STREAM".chars().collect();
    let (window, mut base, mut round) = (4, 0, 0);       // base: first unconfirmed
    let mut got: BTreeMap<usize, char> = BTreeMap::new(); // may arrive with gaps
    let mut seed = 5u32;
    while base < data.len() {
        round += 1;
        let mut lost = vec![];
        for seq in base..(base + window).min(data.len()) {
            if got.contains_key(&seq) { continue; }      // selective ACK told us
            seed = seed.wrapping_mul(1103515245).wrapping_add(12345);
            if (seed >> 16) % 4 == 0 { lost.push(seq); continue; }
            got.insert(seq, data[seq]);
        }
        while got.contains_key(&base) { base += 1; }     // cumulative ACK
        println!("round {round}: ACK {base:>2}, lost {lost:?}");
    }
    println!("{}", got.values().collect::<String>());
}
```

```output
round 1: ACK  2, lost [2]
round 2: ACK  4, lost [4, 5]
round 3: ACK  5, lost [5, 6]
round 4: ACK  5, lost [5]
round 5: ACK  9, lost []
round 6: ACK 12, lost [12]
round 7: ACK 15, lost []
RELIABLE STREAM
```

## The handshake

Before data flows, both sides agree on their starting numbers:

```text
client                         server
   | -------- SYN, seq=x -------> |
   | <--- SYN+ACK, seq=y, ack=x+1 |
   | -------- ACK, ack=y+1 -----> |
   | -------- data -------------> |
```

Why three messages? Each side must learn that the other has received its number. The starting numbers are random, so that nobody can inject packets blindly.

It costs one RTT before the first byte of data can go. Then encryption comes on top. So **reuse connections**: keep-alive, connection pools.

**SYN flood**: an attacker sends only SYNs with false addresses, and the server fills up with half-open connections. **SYN cookies** are the answer: the server remembers nothing but encodes the state in its own sequence number, and gets it back with the third message.

## Saying goodbye

Each side closes its direction with **FIN**. The side that closes first stays in the state **TIME_WAIT** for a minute or two, so that late packets do not disturb a new connection with the same four values. A server with very many short connections can run out of ports that way. Again, the cure is to reuse connections.

**RST** cuts a connection at once: "I know nothing about this". "Connection reset by peer" is that. **"Connection refused"** means that nobody listens on the port. A **timeout** means no answer at all: a firewall drops the packets, or the machine is down. These three messages mean three different things. Read them carefully.

## A stream has no messages

TCP transmits *bytes*, not messages. Two `write`s of 100 bytes may arrive as one `read` of 200, or as 150 and 50. If you expect "one write = one read", you have a bug that shows up only under load.

So you need **framing**: a length in front of each message, or a separator.

```rust
/// Takes complete messages (2 bytes of length, then the text) out of a buffer.
fn messages(buffer: &mut Vec<u8>) -> Vec<String> {
    let mut out = vec![];
    while buffer.len() >= 2 {
        let len = u16::from_be_bytes([buffer[0], buffer[1]]) as usize;
        if buffer.len() < 2 + len { break; }              // wait for the rest
        out.push(String::from_utf8_lossy(&buffer[2..2 + len]).into_owned());
        buffer.drain(..2 + len);
    }
    out
}

fn main() {
    let mut buffer = vec![];
    for piece in [&b"\x00\x02h"[..], b"i\x00\x05he", b"llo\x00\x01"] {   // as reads arrive
        buffer.extend_from_slice(piece);
        println!("{:?}", messages(&mut buffer));
    }
    println!("{} bytes left over", buffer.len());
}
```

```output
[]
["hi"]
["hello"]
2 bytes left over
```

## Two old tricks that quarrel

**Nagle's algorithm** holds small packets back while another one is unconfirmed, to save headers. **Delayed ACK** holds confirmations back by up to 40 ms, hoping to send them along with data. Together: the sender waits for the ACK, and the receiver waits before sending it. If you see mysterious delays of 40 ms, set **`TCP_NODELAY`**. Most interactive programs should.

## Dead connections

If the other machine loses power, you hear nothing. TCP sends nothing when there is nothing to say, so a dead connection looks like a silent one, for hours. Therefore: **timeouts** for everything, and regular **heartbeats** at the application level.

## Head-of-line blocking

TCP delivers in order. If one packet is lost, everything behind it waits in the receiver's buffer, even if it belongs to something unrelated. For several independent streams over one connection, this is a flaw that TCP cannot repair. It was the reason for QUIC.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Three-way handshake | SYN, SYN-ACK, ACK |
| ACK, SACK | Confirmation; one that also reports islands |
| Flow control, receive window | Protecting the receiver |
| Retransmission, RTO | Sending again; the timeout for it |
| TIME_WAIT, CLOSE_WAIT | Waiting after closing; "your program forgot to close" |
| RST | Abrupt end |
| Nagle, TCP_NODELAY | Collecting small packets; not doing so |
| Framing | Marking the borders of messages in a stream |
| Head-of-line blocking | One lost piece holds up the rest |

## Exercises

1. The window is 64 KB and the RTT is 100 ms. What is the maximum speed, however fast the line is?
2. `netstat` shows thousands of connections in CLOSE_WAIT. Whose fault is it?
3. Design a reliable protocol over UDP for a game: positions 60 times a second, and chat messages. Which data needs what?
4. Why can you not detect with TCP alone whether the other *program* has processed your message?

<details><summary>Answers</summary>

1. 640 KB/s, about 5 Mbit/s. That is why **window scaling** exists, which allows up to 1 GB.
2. Your program's: the other side has closed, and you have not called `close`.
3. Positions: number them, never repeat, ignore old ones. Chat: number, confirm, repeat, in order. Both can share a packet.
4. The ACK comes from the kernel as soon as the data is in its buffer. The program may crash before reading it. This is the end-to-end principle: only a confirmation from the application counts.

</details>

## Going deeper

- *TCP/IP Illustrated, Volume 1*, Fall and Stevens.
- "It's always TCP_NODELAY. Every damn time.", Marc Brooker (blog).
- RFC 9293, the present TCP specification.
