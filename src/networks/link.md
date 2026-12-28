# Signals, Ethernet and Wi-Fi

This chapter covers one hop: getting bits from one device to the next, over copper, glass or air.

## Bits on a wire

A signal gets weaker and noisier with distance. You remember Shannon's limit: capacity = bandwidth × log₂(1 + signal/noise). (Here "bandwidth" has its original meaning, a range of frequencies.)

- **Copper** (twisted pair): cheap, up to 10 Gbit/s over 100 m. The wires are twisted so that interference hits both equally and cancels out.
- **Glass fibre**: light, tens of terabits per second in one fibre by using many colours at once (**wavelength-division multiplexing**), and thousands of kilometres with amplifiers.
- **Radio**: no cable, but shared by everybody nearby, and disturbed by walls, distance and microwave ovens.

To carry several bits at once, change the strength and phase of a wave (**modulation**). 256-QAM distinguishes 256 states, 8 bits per symbol. It needs a clear signal. So devices far from the Wi-Fi router use coarser steps, and are slower.

## Ethernet

An Ethernet **frame** looks like this:

```text
[ destination MAC | source MAC | type | payload 46-1500 bytes | CRC ]
      6 bytes         6 bytes     2                               4
```

A **MAC address** (`3c:22:fb:9a:01:7e`) identifies a network interface. The first half names the maker. It is used only within the local network and never crosses a router.

The **MTU** (maximum transmission unit) is the largest payload, usually 1500 bytes. The **CRC** detects damage, and damaged frames are dropped without a word. Repairing that is the job of higher layers.

## Switches

In early Ethernet, all machines hung on one cable. If two spoke at the same time, the signals collided. Both noticed, waited a random time, and tried again. If it collided again, they doubled the range of the random time: **exponential backoff**. You will use this in your own code whenever many clients retry.

Today each machine has its own cable to a **switch**. The switch learns from the sender's address which MAC is at which port. It sends a frame only there, or to all ports (**flooding**) if it does not know yet.

If there are loops in the wiring, flooded frames circle for ever and multiply (**broadcast storm**). So switches switch off redundant links until a tree is left: the **spanning tree protocol**, an application of the graph chapter.

A **VLAN** divides one physical network into several separate ones, by a number in each frame.

## ARP: from IP to MAC

You know the IP address of a neighbour and need its MAC address. **ARP** simply asks everybody: "Who has 192.168.1.7? Tell 192.168.1.2." The owner answers, and the result is cached.

Nobody checks whether the answer is honest. Anybody in the local network can claim to be the router and read along (**ARP spoofing**). This is one reason why encryption at higher layers is necessary even in your own network.

## Wi-Fi

Radio is a shared medium, and a sender cannot hear others while it is sending. So Wi-Fi *avoids* collisions rather than detecting them:

1. Listen. If the channel is busy, wait.
2. When it gets free, wait a random time longer, so that not everybody starts together.
3. Send. The receiver confirms each frame. If the confirmation does not come, repeat.

**Hidden terminals**: two laptops on opposite sides of the router do not hear each other, and collide at the router. Asking for permission first helps (RTS/CTS).

All devices on a channel share its time. One slow device far away holds the channel for long, and slows everybody. Of the advertised speed, half or less arrives.

| Band | Properties |
|---|---|
| 2.4 GHz | goes far, passes walls, crowded, only 3 separate channels |
| 5 GHz | faster, shorter range |
| 6 GHz | the newest, lots of room, shortest range |

More speed comes from wider channels, from **MIMO** (several antennas send different data at once), and from serving several devices in the same time slot (**OFDMA**, since Wi-Fi 6).

**Losses in radio are often not congestion.** That matters for TCP, which long took any loss as a sign of congestion.

Security: WEP is broken, and WPA2 with a weak password can be guessed offline. WPA3 repairs that.

## Mobile networks

The land is divided into **cells**, each with a base station. While you move, you are handed over from one to the next without your connection breaking. The network, not your phone, decides who sends when. Between radio and internet sits a "core" that knows where you are and what you may do. 4G and 5G carry only packets. Voice is one more application.

What's behind the names:

- Each mast divides time and frequency into a grid of small blocks, and hands them out anew to the phones every millisecond (**OFDMA**). A phone with good reception gets denser symbols: more bits per block.
- **Frequencies**: low (700 MHz) goes far and through walls, but has little room. Medium (3.5 GHz) is the usual 5G. High (26 GHz, **mmWave**) is extremely fast, and a hand in front of it is enough to block it.
- **Massive MIMO**: 64 antennas and more direct a beam at each phone, so that several can use the same frequency at once.
- **SIM / eSIM**: a small computer with a secret key. It proves to the network who you are. The key never leaves it.
- **Radio sleep**: without traffic, the radio goes to sleep after seconds. Waking up costs 50 ms to a second. That's why the *first* request on the phone is so slow, and why many small ones drain the battery.
- **Roaming, NAT**: your address is usually shared with thousands (CGNAT) and changes while you travel. QUIC survives this, TCP doesn't.

**Satellite** internet used to mean 36,000 km up and 600 ms of RTT. Low orbits at 550 km bring that to 30–50 ms.

## A checksum of your own

```rust
/// CRC-32, as used by Ethernet, ZIP and PNG: the remainder of a division
/// of polynomials whose coefficients are bits.
fn crc32(data: &[u8]) -> u32 {
    let mut crc = !0u32;
    for &byte in data {
        crc ^= byte as u32;
        for _ in 0..8 {
            crc = if crc & 1 == 1 { crc >> 1 ^ 0xEDB8_8320 } else { crc >> 1 };
        }
    }
    !crc
}

fn main() {
    println!("{:08x}", crc32(b"123456789"));       // the standard test: cbf43926
    println!("{:08x}", crc32(b"123456788"));       // one bit differs
}
```

```output
cbf43926
bcf309b0
```

A CRC finds accidents, not attacks. Anyone can compute a fitting CRC for changed data.

## Jargon you can now read

| Term | Meaning |
|---|---|
| MAC address | Address of a network interface, valid locally |
| Switch / router | Connects within a network / between networks |
| MTU, jumbo frames | Largest payload; 9000 bytes instead of 1500 |
| Broadcast, broadcast domain | To everybody; how far that reaches |
| VLAN | Several logical networks on one physical one |
| ARP | From IP address to MAC address |
| Exponential backoff | Double the waiting time after each failure |
| CSMA/CA | Listen before talking, avoid collisions (Wi-Fi) |
| SSID, WPA | Name of a Wi-Fi network; its encryption |
| Cell, handover, core | Area of a mast; passing on; administration behind it |
| OFDMA, MIMO, mmWave | Dividing into blocks; many antennas; very high frequencies |

## Exercises

1. Two frames are sent through a switch that has just been switched on: A → B, then B → A. Which one is flooded?
2. Why does the Wi-Fi standard require random waiting even if the channel has just become free?
3. You transfer files at home with 20 MB/s over Wi-Fi, though the box says 1200 Mbit/s. Name four reasons.

<details><summary>Answers</summary>

1. The first. From it, the switch learns where A is, so the answer goes directly.
2. All who were waiting would start at the same moment.
3. The overhead of confirmations and waiting, distance and walls, neighbours on the same channel, a device with fewer antennas. Moreover, if the file goes from one wireless device to another, everything crosses the air twice.

</details>

## Going deeper

- *Computer Networks*, Tanenbaum, Feamster and Wetherall, for the lower layers.
- Ben Eater's video series on networking, from the cable up.
