# Edge computing and the internet of things

Light needs about 40 ms from Frankfurt to New York in glass fibre, and back again as long. No faster server changes that. **Edge computing** means: compute *near* the place where the data arise or are needed. The word covers three quite different things, which is why discussions about it are so confusing:

| "Edge" is | Distance to the user | Typical task |
|---|---|---|
| **CDN edge**: hundreds of locations of a provider | 5–30 ms | caching, login check, small functions |
| **On-site edge**: a computer in the factory, shop, mast | 1–5 ms | cameras, machine control, tills |
| **The device** itself | 0 | sensor, phone, car |

Four reasons for it: **latency**, **bandwidth** (100 cameras can't all send to the cloud), **independence** (goes on without the internet), **privacy** (data stay on site). If none of the four applies, compute in one region; it's simpler.

## Functions at the CDN

Cloudflare Workers, Deno Deploy, Fastly Compute. Your code runs in dozens to hundreds of cities. For this, containers would be too heavy; they use **V8 isolates** or Wasm, which start within a few milliseconds. (Amazon's Lambda@Edge is the exception: ordinary Lambda functions in fewer, regional places.)

Good for: redirects, A/B division, checking tokens, resizing pictures, assembling a page from cached parts.

The trap: your *database* is still in Frankfurt. A function in Sydney that asks it six times one after another is *slower* than a server in Frankfurt:

```python
def light(km): return 2 * km / 200_000 * 1000 * 1.5              # ms there and back, 200,000 km/s in glass, 50% detours

user_db, user_edge, edge_db, same = light(16500), light(50), light(16500), 0.5
for queries in (0, 1, 6):
    region = user_db + queries * same
    edge = user_edge + queries * edge_db
    print(f"{queries} database queries: server beside the database {region:4.0f} ms, function near the user {edge:4.0f} ms")
```

```output
0 database queries: server beside the database  248 ms, function near the user    1 ms
1 database queries: server beside the database  248 ms, function near the user  248 ms
6 database queries: server beside the database  250 ms, function near the user 1486 ms
```

So: data must come along to the edge (read replicas, KV stores with *eventual* consistency), or all queries in *one* trip, or the function should run near the *database*. Some providers move it there automatically.

## The internet of things

Billions of devices with a sensor, a radio and little electricity. The technology is in [embedded systems](embedded.md); here it's about many of them together.

### Radio

| | Range | Rate | Battery |
|---|---|---|---|
| Wi-Fi | 50 m | high | days |
| Bluetooth LE | 50 m | moderate | months |
| Zigbee, Thread | 50 m, mesh | low | years |
| **LoRaWAN** | 2–15 km | tiny (bytes per hour) | ten years |
| NB-IoT, LTE-M | mobile network | low | years |

Range, rate, battery life: choose two.

### MQTT

HTTP asks: "Anything new?" With 100,000 devices, mostly asleep, that's a waste. **MQTT** (1999, for oil pipelines over satellite) is publish/subscribe with a **broker** in the middle, and headers of two bytes.

- **Topics** as paths: `house/kitchen/temp`. You subscribe with `+` (one level) or `#` (everything below).
- **QoS 0**: a message arrives at most once. **1**: it arrives at least once. **2**: it arrives exactly once between client and broker.
- **Retained**: the broker keeps the last value, and a new subscriber gets it immediately.
- **Last will**: "if I disappear, announce this". How else do you notice that a device has died?

```python
def matches(pattern, topic):
    p, t = pattern.split("/"), topic.split("/")
    for i, part in enumerate(p):
        if part == "#": return True
        if i >= len(t) or part not in ("+", t[i]): return False
    return len(p) == len(t)

class Broker:
    def __init__(self): self.subs, self.kept, self.wills = [], {}, {}
    def connect(self, client, will=None): self.wills[client] = will
    def subscribe(self, client, pattern):
        self.subs.append((client, pattern))
        for topic, value in self.kept.items():
            if matches(pattern, topic): print(f"    {client} <- {topic} = {value} (retained)")
    def publish(self, topic, value, retain=False):
        print(f"  {topic} = {value}")
        if retain: self.kept[topic] = value
        for client, pattern in self.subs:
            if matches(pattern, topic): print(f"    {client} <- {topic} = {value}")
    def lost(self, client): print(f"  ({client} no longer answers)"); self.publish(*self.wills[client], retain=True)

b = Broker()
b.connect("sensor", will=("house/kitchen/status", "offline"))
b.publish("house/kitchen/temp", 21.5, retain=True)
b.subscribe("heating", "house/+/temp")
b.subscribe("dashboard", "house/#")
b.publish("house/bath/temp", 24.0)
b.lost("sensor")
```

```output
  house/kitchen/temp = 21.5
    heating <- house/kitchen/temp = 21.5 (retained)
    dashboard <- house/kitchen/temp = 21.5 (retained)
  house/bath/temp = 24.0
    heating <- house/bath/temp = 24.0
    dashboard <- house/bath/temp = 24.0
  (sensor no longer answers)
  house/kitchen/status = offline
    dashboard <- house/kitchen/status = offline
```

**CoAP** is the alternative: like HTTP, but tiny and over UDP. **Matter** is the common language for smart homes.

### Looking after 100,000 devices

This is where projects fail, not at the prototype:

- **Identity**: each device has its own key, from the factory, in a secure chip. *Never* use one key for all.
- **Updates** in waves, signed, with A/B storage and automatic return. Without this, a security hole is for ever.
- **Digital twin / device shadow**: the last known and the desired state in the cloud. The device sleeps; when it wakes up, it compares. (The Kubernetes idea again.)
- **Store and forward**: collect while offline, deliver later. So every value needs its *own* time, and the server has to cope with old and duplicate ones.
- **The herd**: after a power cut, 100,000 devices sign in at the same second. So let each device wait for a random time first!
- **End of life**: how long do you supply updates? When the provider switches off its servers, the lamp is junk. In the EU, the Cyber Resilience Act makes security updates a duty.

## Computing on site

A factory with 50 cameras: 50 × 5 Mbit/s for ever to the cloud, or a box on site that detects faults and only reports "part 4711, crack, picture"? **Filter, condense, decide on site; learn and overview in the centre.**

The cluster in the back room: K3s (small Kubernetes) in 2000 shops, controlled through GitOps, must run for days without a connection.

## AI on the device

Small models on microcontrollers (**TinyML**: wake word in 50 KB), phones with an **NPU**. [Quantising and distilling](../llm/inference.md) make it possible. Often two-stage: a tiny model listens for ever, and wakes the larger one.

**Federated learning**: train without collecting the data. The *model* travels to the devices, each learns a little with its own data, and only the *changes* come back and are averaged:

```python
import random
random.seed(2)
truth = (3.0, -1.0)
def local_data(centre): return [(x, truth[0] * x + truth[1] + random.gauss(0, 0.3)) for x in (random.gauss(centre, 0.5) for _ in range(20))]
phones = [local_data(c) for c in (-2, -1, 0, 1, 2)]                       # every phone sees another part of the world

def train(w, data, steps=5, rate=0.05):
    a, b = w
    for _ in range(steps):
        a, b = (a - rate * 2 * sum((a * x + b - y) * x for x, y in data) / len(data),
                b - rate * 2 * sum((a * x + b - y) for x, y in data) / len(data))
    return a, b

model = (0.0, 0.0)
for round_ in range(1, 31):
    updates = [train(model, d) for d in phones]                           # happens on the phones
    model = tuple(sum(u[i] for u in updates) / len(updates) for i in (0, 1))    # the server sees only these
    if round_ in (1, 5, 30): print(f"round {round_:>2}: y = {model[0]:.2f} x + {model[1]:.2f}")
alone = train((0.0, 0.0), phones[4], steps=150)
print(f"one phone alone:  y = {alone[0]:.2f} x + {alone[1]:.2f}   (truth: 3 x - 1)")
```

```output
round  1: y = 1.64 x + -0.23
round  5: y = 2.95 x + -0.79
round 30: y = 3.02 x + -1.02
one phone alone:  y = 2.46 x + 0.12   (truth: 3 x - 1)
```

The changes can still reveal something about the data. That's why one adds *secure aggregation* (the server sees only the sum) and noise (**differential privacy**, → [advanced cryptography](../security/advanced-crypto.md)). Used for keyboard suggestions and among hospitals.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Edge, fog, PoP | Near the user; something in between; location of a CDN |
| Isolate, cold start | Lightweight sandbox; first slow start |
| MQTT, broker, QoS | Publish/subscribe for devices; centre; delivery guarantee |
| Retained message, last will | Last value for newcomers; message in case of death |
| LPWAN, LoRaWAN | Far-reaching, economical radio; a kind of it |
| Gateway | Translates between radio and the internet |
| OTA | Update over the air |
| Device shadow, digital twin | State in the cloud; model of the real thing |
| Provisioning | First set-up with an identity |
| TinyML, NPU | ML on the smallest devices; arithmetic unit for it |
| Federated learning | Model to the data instead of data to the model |

## Exercises

1. Give MQTT patterns for: all temperatures; everything in the bath; the status of all rooms.
2. A page needs a login check, a personal greeting and a list of products. What runs at the edge?
3. A device measures every minute and is offline for two days. What arrives afterwards, and what must the server be prepared for?

<details><summary>Answers</summary>

1. `house/+/temp`, `house/bath/#`, `house/+/status`.
2. Checking the token (public key is enough) and the product list from the cache. The greeting from the token or a KV copy.
3. 2880 values at once, with old time stamps, possibly duplicated. Alarms on "current value" must look at the measurement time.

</details>

## Going deeper

- "MQTT Essentials" (HiveMQ, free series).
- "How Workers works" (Cloudflare documentation): isolates explained.
- "Communication-Efficient Learning of Deep Networks from Decentralized Data", McMahan et al.: federated learning.
