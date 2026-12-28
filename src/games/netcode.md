# Netcode for multiplayer games

Two players see the same world, 80 ms apart. By the time you hear of something, it is already past. A bank can wait. A shooter cannot. **Netcode** is the art of hiding this.

## Who is in charge?

**Peer-to-peer**: every player's computer talks to every other. There are no server costs. But everybody can cheat, and the slowest connection holds up the rest.

**Authoritative server**: clients send only *inputs*. The server calculates the world and sends results. "Never trust the client" from the security part applies here in full.

Two basic models of *what* is sent:

**Lockstep**: only the inputs are sent, and every computer simulates the same thing **deterministically**. This needs tiny amounts of data, even with 10,000 units, so it suits strategy games. The price is that everyone waits for everyone's input. And one difference in a floating-point bit makes the worlds drift apart (**desync**).

**State synchronisation**: the server sends positions. For shooters, role-playing games.

## Three tricks against latency

If a client only showed what the server says, you'd see your own step 80 ms after the key press. Unbearable.

### 1. Prediction

Execute your *own* input immediately, and assume that the server will come to the same result. If its answer comes, it is about the *past*. So: take the server's state, and replay all inputs that it has not yet processed (**reconciliation**).

```rust
use std::collections::VecDeque;

fn apply(x: i32, input: i32, wall: i32) -> i32 { (x + input).min(wall) }

fn main() {
    let latency = 3;                                                  // ticks, one way
    let (mut to_server, mut to_client) = (VecDeque::new(), VecDeque::new());
    let (mut server, mut predicted) = (0, 0);
    let mut pending: VecDeque<(u32, i32)> = VecDeque::new();          // not confirmed yet
    println!("tick  server  shown (predicted)  without prediction");
    let mut confirmed = 0;
    for tick in 0..14u32 {
        let input = if tick < 8 { 1 } else { 0 };
        to_server.push_back((tick + latency, tick, input));
        pending.push_back((tick, input));
        predicted = apply(predicted, input, 100);                     // the client knows no wall at 5
        while to_server.front().is_some_and(|m| m.0 <= tick) {
            let (_, id, input) = to_server.pop_front().unwrap();
            server = apply(server, input, 5);                         // the truth
            to_client.push_back((tick + latency, id, server));
        }
        while to_client.front().is_some_and(|m| m.0 <= tick) {
            let (_, id, x) = to_client.pop_front().unwrap();
            confirmed = x;
            while pending.front().is_some_and(|p| p.0 <= id) { pending.pop_front(); }
            predicted = pending.iter().fold(x, |x, &(_, input)| apply(x, input, 100));   // replay
        }
        println!("{tick:>4} {server:>7} {predicted:>7} {confirmed:>19}");
    }
}
```

```output
tick  server  shown (predicted)  without prediction
   0       0       1                   0
   1       0       2                   0
   2       0       3                   0
   3       1       4                   0
   4       2       5                   0
   5       3       6                   0
   6       4       7                   1
   7       5       8                   2
   8       5       8                   3
   9       5       8                   4
  10       5       8                   5
  11       5       7                   5
  12       5       6                   5
  13       5       5                   5
```

The client moves without delay. Only where it was wrong (an obstacle it doesn't know about) does it jump back. In reality you smooth the correction over a few frames.

### 2. Interpolation

You cannot predict *others*, since you do not know their inputs. So show them slightly *in the past*, about 100 ms, between two known states. Smooth, even if one packet is missing.

**Extrapolation** (dead reckoning: "it flies on straight ahead") is an alternative for vehicles and aeroplanes.

### 3. Lag compensation

You aim at an opponent whom you see 100 ms + latency in the past. If you hit on your screen, should it count? The server keeps the last second of all positions, and *rewinds the world* to what you saw when it checks the shot.

The side effect: you were already behind the wall, and die nevertheless. On the shooter's screen, you were not. *Somebody* has to be disappointed, and one decides in favour of the shooter.

## Rollback

For fighting games, where each frame counts. Everybody simulates everything immediately, and *guesses* the inputs of the others ("the same as in the last frame", mostly correct). If the real one arrives and was different: go back to that frame, and simulate forward again, all within one frame. Requires: deterministic, fast, state can be copied. **GGPO** is the well-known library, `ggrs` the one in Rust.

## What goes over the line

**UDP**, or QUIC datagrams / WebRTC in the browser. TCP would hold up 10 new positions because of one lost old one. On top of it your own thin layer: numbers, confirmations, a reliable channel for what's important (chat, "door open"), an unreliable one for positions.

**Saving bandwidth**, 20–60 packets per second:

- **Quantise**: position in 16 bits instead of 32; rotation: the three smallest components in 9–10 bits each.
- **Delta**: only the difference from the last *confirmed* state.
- **Relevance** (interest management): send only what is close or visible. This also helps against cheats that show everything.
- **Priority**: near things more often.

```rust
struct Bits { bytes: Vec<u8>, used: usize }
impl Bits {
    fn put(&mut self, value: u32, count: usize) {
        for i in 0..count {
            if self.used % 8 == 0 { self.bytes.push(0); }
            *self.bytes.last_mut().unwrap() |= ((value >> i & 1) as u8) << (self.used % 8);
            self.used += 1;
        }
    }
}
fn quantise(v: f32, lo: f32, hi: f32, bits: usize) -> u32 {
    ((v.clamp(lo, hi) - lo) / (hi - lo) * ((1u32 << bits) - 1) as f32).round() as u32
}

fn main() {
    let mut b = Bits { bytes: vec![], used: 0 };
    let (x, y, angle, health, jumping) = (123.456, -20.0, 271.0, 87, true);
    b.put(quantise(x, -512.0, 512.0, 16), 16);
    b.put(quantise(y, -512.0, 512.0, 16), 16);
    b.put(quantise(angle, 0.0, 360.0, 9), 9);
    b.put(health, 7);
    b.put(jumping as u32, 1);
    let back = quantise(x, -512.0, 512.0, 16) as f32 / 65535.0 * 1024.0 - 512.0;
    println!("{} bits in {} bytes instead of 17; x is off by {:.1} mm", b.used, b.bytes.len(), (back - x).abs() * 1000.0);
}
```

```output
49 bits in 7 bytes instead of 17; x is off by 6.8 mm
```

## Cheating

- The server checks: is this speed possible? Is there ammunition?
- Only send what the client may know.
- **Aimbots** only move the mouse. That can only be detected statistically, or on the player's computer (which is a serious encroachment).
- Reports, replays, bans.

## Around it

**Matchmaking** chooses opponents by ability (Elo, Glicko, TrueSkill) *and* by latency. **Relays** hide IP addresses and get through NATs. A server for each match: one process, started when needed, thrown away afterwards.

## Which one?

| Game | Model |
|---|---|
| Turn-based | HTTP or WebSocket, nothing special |
| Strategy with many units | lockstep |
| Fighting game, 2 players | rollback |
| Shooter, action | server + the three tricks |
| Cooperative with friends | the host is the server |

Plan it **from the start**. Adding it to a finished game means rewriting nearly everything.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Authoritative | The server's word counts |
| Client prediction, reconciliation | Doing at once; correcting |
| Snapshot interpolation | Between known states |
| Lag compensation, rewind | Turning back for hits |
| Lockstep, rollback | Waiting for all; guessing and repeating |
| Desync | Worlds have drifted apart |
| Tick rate | Steps per second of the server |
| Interest management | Only sending relevant things |
| Rubber banding | Visible jumping back |

## Exercises

1. In the first program, why does the player go to 8 at first, and when do they come back?
2. Why does lockstep need no lag compensation?
3. 64 players, 30 updates/s, 20 bytes per player: how much bandwidth does the server send?

<details><summary>Answers</summary>

1. The client does not know about the wall at 5. The input of tick 5 is the first to hit it, and the server's answer to that arrives 6 ticks later, at tick 11. Each further answer takes away one more wrong step.
2. All see exactly the same at the same (delayed) tick.
3. 64 × 63 × 30 × 20 B = 2.4 MB/s ≈ 19 Mbit/s, plus headers.

</details>

## Going deeper

- "Fast-Paced Multiplayer", Gabriel Gambetta: four parts with a live demonstration.
- gafferongames.com: "Networked Physics", "Building a Game Network Protocol".
- "Overwatch Gameplay Architecture and Netcode", Timothy Ford (GDC talk).
