# Real-time protocols and RPC

HTTP works like letters: you ask, you get an answer. What if the *server* has something to say (a new message, a price)? Or if a function on another computer should feel like a local one?

## From the server to the client

**Polling.** Ask every few seconds: "Anything new?" Simple and robust, with many empty answers, and on average half an interval too late.

**Long polling.** The server holds the request open until there is something. Works everywhere.

**Server-sent events** (SSE). A response that never ends, line by line. It goes in one direction only, and is plain HTTP. The browser reconnects by itself and says which event it saw last. Ideal for notifications and for streaming the text of a language model.

```text
Content-Type: text/event-stream

id: 41
data: {"price": 101}

id: 42
data: {"price": 103}
```

**WebSocket.** Begins as an HTTP request (`Upgrade: websocket`) and then turns into a connection for messages in both directions. For chat, collaborative editing, games. The price: long-lived connections. Load balancers, deployments and reconnection need thought, and after a restart 100,000 clients come back all at once (jitter!).

**WebTransport**: the newer one over HTTP/3, with several streams and with messages that may be lost.

**Webhook**: the reverse, between servers. "If something happens, call *my* URL." The receiver should check the signature, answer quickly, do the work later, and expect repeats.

Choose the simplest one that fits. Polling every 10 seconds is often quite enough. If in doubt between SSE and WebSocket: does the client really need to send a lot?

## Voice and video

In a conversation, more than about 150 ms of delay in one direction disturbs. There is no time to send lost packets again. So **RTP** runs over UDP, with timestamps and sequence numbers.

- **Jitter buffer**: the receiver holds packets for a moment to smooth over variations. Larger means smoother, and later.
- **Loss concealment**: invent a gap of 20 ms from what came before. **Forward error correction**: send some redundancy along.
- The encoder adapts its bit rate to the network continuously.

**WebRTC** packs all this into the browser, with ICE for getting through the NAT and mandatory encryption. For groups, an **SFU** server receives each stream once and passes it on. Without it, each participant would upload to every other.

For films, delay is irrelevant and quality counts. **HLS** and **DASH** cut the video into pieces of a few seconds, in several qualities, as ordinary HTTP files. The player chooses each time which quality fits the bandwidth (**adaptive bitrate**), and any CDN can cache them.

## Remote procedure calls

**RPC**: call a function that runs on another computer. From a description, a tool generates code for both sides (**stubs**), which packs the arguments, sends them, and unpacks the result.

**gRPC** is the best known. It uses HTTP/2 and **Protocol Buffers**:

```text
message Order { int32 id = 1; string item = 2; int32 count = 3; }

service Shop {
  rpc Place (Order) returns (Receipt);
  rpc Watch (Order) returns (stream Status);
}
```

The field *numbers* go over the wire, not the names. This makes the messages small, and allows change: unknown fields are ignored and missing ones get a default value. The rule: **never reuse a number.** (Comparison with JSON, Avro and others: [data formats](../backend/formats.md).)

The encoding is worth a look. Small numbers take few bytes (**varint**: 7 bits per byte, and the top bit says "more follows"):

```rust
fn varint(mut n: u64, out: &mut Vec<u8>) {
    while n >= 0x80 { out.push(n as u8 | 0x80); n >>= 7; }
    out.push(n as u8);
}
fn number(field: u64, value: u64, out: &mut Vec<u8>) {
    varint(field << 3, out);                          // wire type 0: varint
    varint(value, out);
}
fn text(field: u64, value: &str, out: &mut Vec<u8>) {
    varint(field << 3 | 2, out);                      // wire type 2: length, then bytes
    varint(value.len() as u64, out);
    out.extend(value.bytes());
}

fn main() {
    let mut order = vec![];
    number(1, 300, &mut order);
    text(2, "tea", &mut order);
    number(3, 2, &mut order);
    println!("{:02x?}", order);
    println!("{} bytes; as JSON {}", order.len(), r#"{"id":300,"item":"tea","count":2}"#.len());
}
```

```output
[08, ac, 02, 12, 03, 74, 65, 61, 18, 02]
10 bytes; as JSON 33
```

## The lie of RPC

A remote call *looks* like a local one, and is not:

- It is 100,000 times slower.
- It can fail in ways a local call cannot. If no answer comes: did it not arrive? Is it still running? Has it been done, and only the answer got lost? **You cannot know.**
- Arguments are copied. No pointers.
- The other side may be an older version.

These errors in thinking are collected in the **fallacies of distributed computing**: "The network is reliable. Latency is zero. Bandwidth is infinite. The network is secure. Topology doesn't change. There is one administrator. Transport cost is zero. The network is homogeneous." All of them wrong.

So every remote call needs a **deadline**, a plan for retrying (idempotent?), and a plan for failure. gRPC passes the deadline on along the entire chain: if only 80 ms are left, nobody needs to begin a job of 200 ms.

## REST, gRPC, GraphQL?

- For a public API, use HTTP with JSON. Everybody can call it with `curl`.
- Between your own services with many calls: gRPC. Types, speed, streaming.
- Many different clients that each need a different selection of data: GraphQL.

More on this in the backend part.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Push / pull | The sender starts / the receiver asks |
| SSE, WebSocket, WebRTC | One-way stream; two-way messages; media between browsers |
| Pub/sub | Publish on topics, everybody interested receives |
| Webhook | A call to your URL when something happens |
| IDL, schema | The description from which code is generated |
| Stub, marshalling | Generated deputy; packing arguments |
| Deadline propagation | Passing on the remaining time |
| Jitter buffer | Evens out varying delay |
| SFU, MCU | Passes streams on; mixes them into one |

## Exercises

1. Which technique for: (a) progress of a file conversion, (b) a multiplayer drawing board, (c) "payment received" from a provider, (d) a weather display?
2. In the message above, `item` is renamed to `product`, and later `count` is deleted and the number 3 is given to `price`. Which change is harmless?
3. An RPC "charge 10 €" runs into a timeout. What do you do?

<details><summary>Answers</summary>

1. (a) SSE or polling. (b) WebSocket. (c) Webhook. (d) Polling every few minutes.
2. The renaming. With the reuse, old programs read a price as a number of items. Mark deleted numbers as `reserved`.
3. Retry with the *same* idempotency key, so that the server recognises it. Without such a key: ask for the status first.

</details>

## Going deeper

- "WebRTC for the Curious" (free online book).
- Protocol Buffers documentation, "Encoding".
- "A Note on Distributed Computing", Waldo et al., 1994: why remote calls should not pretend to be local.
