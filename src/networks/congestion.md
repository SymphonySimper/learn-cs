# Congestion control and performance

In October 1986, the speed between two sites in California fell from 32,000 to 40 bits per second. Routers were overloaded and dropped packets. Senders noticed the losses and sent everything again. That overloaded the routers even more. The internet had its first **congestion collapse**. The cure, by Van Jacobson, still keeps it running.

## The problem

A sender knows neither the path nor who else is using it. It has to find out how fast it may send, from nothing but ACKs and losses. And it should be fair to strangers, voluntarily.

So besides the receiver's window, there is a **congestion window** (cwnd), the sender's own estimate of how much the network can bear. The smaller of the two counts.

## The classic algorithm

**Slow start.** Begin with 10 packets, and double each RTT. (It is slow only in comparison with the time before, when everybody sent a full window at once.)

**Congestion avoidance.** From a threshold on, add only one packet per RTT.

**On loss**, take it as a sign of congestion and halve the window.

Additive increase, multiplicative decrease, **AIMD**, gives the famous sawtooth. And it leads to fairness: two connections that share a line approach equal shares, because the larger one loses more at each halving.

```rust
fn main() {
    let capacity = 100.0;                        // packets per round trip
    let (mut a, mut b) = (80.0f64, 5.0f64);      // very unequal at first
    for rtt in 0..=400 {
        if rtt % 80 == 0 { println!("RTT {rtt:>3}: a={a:>5.1}  b={b:>5.1}"); }
        if a + b > capacity { a /= 2.0; b /= 2.0; }   // both see a loss
        else { a += 1.0; b += 1.0; }
    }
}
```

```output
RTT   0: a= 80.0  b=  5.0
RTT  80: a= 48.8  b= 39.4
RTT 160: a= 46.6  b= 45.4
RTT 240: a= 48.1  b= 47.9
RTT 320: a= 50.0  b= 50.0
RTT 400: a= 26.0  b= 26.0
```

## Better ones

- **CUBIC** (the default on Linux, Windows and macOS) grows along a cubic curve: quickly back towards the last good value, carefully around it, then boldly beyond. On fast long lines, "plus one per RTT" would take hours.
- **BBR** (Google) does not wait for losses. It measures the highest throughput and the lowest RTT, and sends at just that rate. It is much better on lines with random losses, such as radio, and debated because of its fairness to others.
- **ECN**: routers *mark* packets when queues grow, instead of dropping them. **DCTCP** uses this in data centres.

## Bufferbloat

If memory is cheap, router makers build in large buffers. Loss-based algorithms fill any buffer to the brim, since only then is something lost. So packets wait for seconds. You know the effect: somebody uploads a video, and your video call falls apart although "there is enough bandwidth".

The cure is **active queue management** (CoDel, FQ-CoDel, CAKE): give each flow its own queue, and drop early when packets *wait* too long. Good home routers call it SQM.

The general lesson: **a long queue is not a reserve, but a delay.** You saw this in the probability chapter. It holds for thread pools, message queues and to-do lists too.

## Consequences for your programs

**New connections are slow.** With a window of 10 packets (about 14 KB) at first, a transfer of 100 KB needs 4 round trips besides the handshake. Reuse connections. And the first 14 KB of a page matter most.

**Distance costs throughput.** With losses, the achievable rate falls in proportion to 1/RTT (and to \\( 1/\sqrt{\text{loss}} \\)). A CDN near the user does not only shorten latency. It raises throughput.

**Several connections** get several shares. That is why browsers opened six at once, which is rather unfair. HTTP/2 brought it back to one.

## Retries, at your level

The collapse of 1986 repeats itself daily in microservices. A server gets slow, clients run into timeouts and try again, the load doubles, and the server dies (**retry storm**, a **metastable failure**: it stays down even after the cause is gone). The rules correspond to those of TCP:

- **Exponential backoff** with **jitter** (randomness), so that they do not all come back at the same moment.
- A **retry budget**: at most 10% additional requests.
- **Circuit breaker**: after many failures, stop asking for a while.
- Repeat only what is **idempotent**, meaning harmless when done twice.
- Do not retry at each of five layers: 3 tries each make 3⁵ = 243 requests from one.

## Measuring

```bash
curl -o /dev/null -s -w 'dns %{time_namelookup}  tcp %{time_connect}  tls %{time_appconnect}  first byte %{time_starttransfer}  total %{time_total}\n' https://example.org
```

```bash
ss -ti
```

The second shows the congestion window, RTT and retransmissions for each connection on Linux. `iperf3` measures throughput between two of your machines. `mtr` combines ping and traceroute over time. (Routers often answer pings with low priority. A loss at a hop in the middle that does not continue to the end is harmless.)

## Jargon you can now read

| Term | Meaning |
|---|---|
| cwnd | Congestion window |
| Slow start, AIMD | Doubling at the start; +1 and halving |
| CUBIC, BBR | The common algorithms today |
| Goodput | Useful data per second |
| Bufferbloat | Delay by overfull queues |
| Tail drop, AQM | Dropping when full; dropping early with sense |
| Jitter | Varying delay; or deliberate randomness in retries |
| Retry storm | Repetitions that make the overload worse |
| Metastable failure | It stays broken after the trigger has gone |

## Exercises

1. Starting with 10 packets of 1460 bytes and doubling, how many RTTs does 1 MB need?
2. Why may the sender not treat a loss in Wi-Fi like one in a full router? What does the link layer do about it?
3. 1000 clients lose their connection to your server at the same moment and retry after exactly 1, 2, 4, 8 seconds. Draw the load. Then improve it.

<details><summary>Answers</summary>

1. 1 MB is about 685 packets. 10 + 20 + 40 + 80 + 160 + 320 = 630, plus a seventh round. So 7 RTTs. With 100 ms that is 0.7 s, though the line may be able to do 1 Gbit/s.
2. There is no congestion, and halving only wastes capacity. Wi-Fi repeats lost frames itself, so that TCP sees them only as delays.
3. Peaks of 1000 requests at each moment. Choose a random time between 0 and the current limit (**full jitter**), and the load spreads evenly.

</details>

## Going deeper

- "Congestion Avoidance and Control", Van Jacobson, 1988 (paper).
- "BBR: Congestion-Based Congestion Control" (ACM Queue).
- "Exponential Backoff And Jitter", AWS Architecture Blog.
