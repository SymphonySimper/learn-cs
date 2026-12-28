# Industry, cars and aircraft

In a web shop, an error costs an order. In a press, it costs a hand. This chapter visits software that moves things: factories, power stations, cars, aircraft. The technology is [embedded](embedded.md). What's different is the way of *thinking* about failure, and you can use that everywhere.

## Factories: the pyramid

```text
ERP          orders, stock                          days
MES          what is made on which machine?         hours
SCADA/HMI    screens for the operators              seconds
PLC          controls the machine                   milliseconds
sensors, motors
```

A **PLC** (programmable logic controller) is a robust computer in the control cabinet which has been doing the same thing since 1968, 24 hours a day:

```text
read all inputs → run the program once → write all outputs → again, every 1–10 ms
```

You know this from the game loop. All inputs are *frozen* at the beginning, so nothing changes in the middle. No races. The usual language looks like a circuit diagram (**ladder logic**), so that electricians can read it. The classic: start and stop buttons with self-holding.

```python
def scan(inputs, motor):
    #   --[start]--+--[/stop]--[/guard open]--( motor )--
    #   --[motor]--+
    return (inputs["start"] or motor) and not inputs["stop"] and not inputs["guard_open"]

motor = False
events = [("at rest", {}), ("start pressed", {"start": 1}), ("start released", {}), ("guard opened", {"guard_open": 1}),
          ("guard closed", {}), ("start pressed", {"start": 1}), ("start and stop", {"start": 1, "stop": 1})]
for text, on in events:
    motor = bool(scan({"start": 0, "stop": 0, "guard_open": 0} | on, motor))
    print(f"{text:<16} motor {'RUNS' if motor else 'off'}")
```

```output
at rest          motor off
start pressed    motor RUNS
start released   motor RUNS
guard opened     motor off
guard closed     motor off
start pressed    motor RUNS
start and stop   motor off
```

Notice line 5: if the guard is closed again, the motor does *not* start by itself. That's intended, and prescribed. After every fault, a person has to start it deliberately.

And real stop buttons are wired so that current flows when they're *not* pressed. If the wire breaks, it stops (**fail-safe**).

**Protocols**: **Modbus** (1979, simple, no protection whatsoever), **PROFINET**, **EtherCAT** (the frame passes through all devices, each reads and writes in flight), **OPC UA** (modern, typed, encrypted; the bridge to IT).

**OT and IT**: operational technology lives 20–30 years, can't be updated at night, and availability comes before everything else. Protocols without passwords were fine as long as nothing was connected. **Stuxnet** (2010) destroyed centrifuges while the screens showed normal values. That is why networks are separated, with and one-way gateways ([company networks](../networks/enterprise.md)).

**Predictive maintenance**: measure vibration, FFT ([signals](../media/signals.md)), recognise a bearing by its frequency weeks before it breaks.

## Cars

A modern car has 50–100 control units and over 100 million lines of code.

- **CAN bus**: all on two wires, no addresses, but message numbers. The *lower number wins*, and without a collision destroying anything: a 0 overrides a 1 on the wire, and a sender that writes 1 but reads 0 stops sending. Brakes have low numbers, the radio high ones.
- CAN has **no sender authentication**. In 2015, researchers drove a Jeep into a ditch over the internet, through the radio.
- **Automotive Ethernet** for cameras, **LIN** for windows, **UDS/OBD-II** for diagnosis.
- **AUTOSAR**: a common architecture for the software in cars. The trend: few large computers instead of 100 small ones, and updates over the air ("software-defined vehicle").

```python
def arbitrate(ids, bits=11):
    alive = set(ids)
    for b in reversed(range(bits)):
        wire = min(i >> b & 1 for i in alive)                      # 0 is dominant
        alive = {i for i in alive if i >> b & 1 == wire}           # who sent 1 and reads 0 gives up
    return alive.pop()
waiting = {0x3D0: "radio", 0x0A0: "brakes", 0x1F4: "engine", 0x0A4: "steering"}
while waiting:
    i = arbitrate(waiting); print(f"{i:#05x} {waiting.pop(i)}", end="  ")
print()
```

```output
0x0a0 brakes  0x0a4 steering  0x1f4 engine  0x3d0 radio
```

## Aircraft and space

**DO-178C** divides software by the *effect* of a failure: from level A (catastrophic) to E (no effect). For A: every requirement traceable to code and test, and every condition tested in isolation (**MC/DC**). Costs ten to a hundred times ordinary software.

- **Redundancy**: three computers vote (**TMR**). Often made by different teams with different processors (**dissimilar**), since three identical ones make the same mistake at the same time.
- **Ariane 5** (1996): code taken over from Ariane 4, a 64-bit number into 16 bits, exception. Both computers, identical, switched off. 37 seconds, 370 million dollars.
- **Boeing 737 MAX** (2018/19): a system trusted *one* sensor, pushed the nose down again and again, and wasn't mentioned to the pilots. 346 dead. The code did what the specification said.

In space: radiation flips bits, so ECC, watchdogs, "safe mode": in case of doubt, point the solar cells to the sun and wait for instructions.

## Thinking about safety

*Safety* (nobody gets hurt) isn't *security* (nobody attacks), but today you can't have the first without the second.

1. **Hazard analysis**: what could happen? How bad would it be, how often could it happen, and could a person still control it? This gives a level: **SIL** (industry), **ASIL A–D** (cars, ISO 26262), DAL (aviation).
2. **FMEA**: for each part: how can it fail, what follows from that, how do we notice it?
3. **Fault tree**: from the accident backwards: which combinations lead to it?
4. **Safe state**: what does the system do if it no longer knows what to do? A machine should stop. An aircraft must *not* stop. That is the hardest question of all.
5. **Independent layers**: the simple thing monitors the clever thing. A mechanical emergency stop doesn't trust the software.

Numbers combine badly: if two failures are *independent*, multiply; but floods, power cuts and shared bugs hit both (**common cause**).

**STPA** (Nancy Leveson): many accidents happen without *anything* breaking. Every part works as specified, but the interplay is wrong. Then it doesn't help to make parts more reliable.

You can take some of this with you to the web. Define the safe state. Have stop buttons that work without the system. Do not restart automatically after a fault. Monitor with something simpler than what's monitored. And ask not only "how likely?", but also "how bad?".

## Jargon you can now read

| Term | Meaning |
|---|---|
| PLC, ladder logic | Machine controller; its circuit-like language |
| SCADA, HMI | Supervising plants; operating screen |
| MES, ERP | Controlling production; the whole firm |
| OT | Operational technology |
| Fieldbus, Modbus, OPC UA | Networks in the factory; old; modern |
| ECU, CAN, OBD | Control unit; car network; diagnosis port |
| Fail-safe, fail-operational | Fails into safety; must go on working |
| SIL, ASIL, DAL | Levels of required care |
| FMEA, fault tree | From the part to the effect; from the accident to the causes |
| TMR, dissimilar redundancy | Two out of three; built differently |
| MC/DC | Each condition shown to matter on its own |
| Safety, security | Against accidents; against attackers |

## Exercises

1. In the CAN example, one device sends number 0 without stopping. What happens? What's it called in other networks?
2. Do an FMEA with three lines for an online payment.
3. What is the safe state of: a lift, a traffic light, a heart pump, a self-driving car on the motorway?

<details><summary>Answers</summary>

1. Nobody else gets a turn: starvation, denial of service. Real devices have error counters which switch them off.
3. Lift: hold, doors at a floor. Light: all flashing yellow. Pump: *go on*, with fixed values and an alarm. Car: difficult; slow down, reach the hard shoulder. Stopping in the middle isn't safe.

</details>

## Going deeper

- *Engineering a Safer World*, Nancy Leveson. Free online.
- "Ariane 5 Flight 501 Failure: Report by the Inquiry Board", 1996. Short and very readable.
- *Better Embedded System Software*, Philip Koopman, and his lectures on safety.
- "Remote Exploitation of an Unaltered Passenger Vehicle", Miller and Valasek.
