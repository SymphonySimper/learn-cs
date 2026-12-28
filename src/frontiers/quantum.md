# Quantum computing

There is no other subject about which so much nonsense is written. "Tries out all solutions at the same time" is wrong. What really happens is stranger, can be understood with linear algebra, and simulated in 40 lines.

## Qubits

A bit is 0 or 1. A **qubit** has two complex numbers, the **amplitudes**:

\\[ \alpha |0\rangle + \beta |1\rangle, \qquad |\alpha|^2 + |\beta|^2 = 1 \\]

If you **measure**, you get 0 with probability \\( |\alpha|^2 \\), otherwise 1. After that the state is destroyed; it *is* now what you measured.

What's the difference from an ordinary, unknown coin? Probabilities are never negative. Amplitudes are, and so they can **cancel each other out** (**interference**). That's the entire source of power.

n qubits: \\( 2^n \\) amplitudes. With 300 qubits, more numbers than atoms in the universe. But when measuring, you get only n bits out of it. *That's* why "all solutions at the same time" is misleading: you calculate with all of them, but may only take a single random one.

The art of quantum algorithms: arrange the interference so that the *wrong* answers cancel each other out.

## Gates

Operations are matrices that preserve length (**unitary**), and so always reversible.

- **X**: swaps 0 and 1.
- **H** (Hadamard): makes an equal superposition from 0. Twice H = nothing: the paths to 1 cancel out.
- **CNOT**: flips the second if the first is 1. Creates **entanglement**.

## Grover's search

Among N = 2ⁿ entries, one is marked. Classically: N/2 attempts on average. Grover's algorithm needs about \\( \frac{\pi}{4}\sqrt N \\).

Two steps, repeated: turn the sign of the marked amplitude, then reflect all of them about their mean. The marked one grows a little each time.

```python
import math, random
random.seed(0)

class Register:
    def __init__(self, n): self.n, self.a = n, [1.0] + [0.0] * (2 ** n - 1)
    def h(self, q):                                                         # Hadamard on qubit q
        for i in range(len(self.a)):
            if not i >> q & 1:
                j = i | 1 << q
                self.a[i], self.a[j] = (self.a[i] + self.a[j]) / math.sqrt(2), (self.a[i] - self.a[j]) / math.sqrt(2)
    def cnot(self, control, target):
        for i in range(len(self.a)):
            if i >> control & 1 and not i >> target & 1:
                j = i | 1 << target
                self.a[i], self.a[j] = self.a[j], self.a[i]
    def measure(self): return random.choices(range(len(self.a)), [x * x for x in self.a])[0]

r = Register(1); r.h(0); print("H once: ", [round(x, 2) for x in r.a])
r.h(0); print("H twice:", [round(x, 2) + 0.0 for x in r.a], " <- the paths to 1 cancelled out")

def pair():
    r = Register(2); r.h(0); r.cnot(0, 1); return format(r.measure(), "02b")
print("entangled pairs:", " ".join(pair() for _ in range(12)))

n, secret = 8, 173
r = Register(n)
for q in range(n): r.h(q)
for step in range(1, 25):
    r.a[secret] = -r.a[secret]                                             # the oracle marks
    mean = sum(r.a) / len(r.a)
    r.a = [2 * mean - x for x in r.a]                                      # reflect about the mean
    if step in (1, 4, 8, 12, 24): print(f"Grover step {step:>2}: chance of measuring {secret}: {r.a[secret] ** 2:.1%}")
```

```output
H once:  [0.71, 0.71]
H twice: [1.0, 0.0]  <- the paths to 1 cancelled out
entangled pairs: 11 11 00 00 11 00 11 00 00 11 11 11
Grover step  1: chance of measuring 173: 3.5%
Grover step  4: chance of measuring 173: 28.5%
Grover step  8: chance of measuring 173: 76.4%
Grover step 12: chance of measuring 173: 100.0%
Grover step 24: chance of measuring 173: 0.6%
```

12 steps rather than an average of 128. And if you go on for too long, you *lose* it again. (The simulation, of course, has to look at all 256 amplitudes at each step. That's exactly what a real quantum computer spares itself.)

## Entanglement

The pairs are always 00 or 11, no matter how far apart. But you can't send anything with it: each side sees only random numbers, and the agreement shows only when comparing. Bell's theorem (experimentally confirmed, Nobel Prize 2022): this can't be explained by values that were secretly agreed beforehand and only act locally.

## Shor's algorithm

Factorises numbers in polynomial time. Core: finding the period of \\( a^x \bmod N \\), with a quantum Fourier transform that concentrates the amplitudes on the right frequency. That breaks RSA, Diffie–Hellman and elliptic curves.

When? One needs thousands of *error-free* qubits, i.e. on today's estimates hundreds of thousands to millions of real ones. Nobody knows the year. But someone who records traffic today can decrypt it then ("harvest now, decrypt later"). Therefore, the switch to **post-quantum cryptography** (ML-KEM, ML-DSA, standardised in 2024) is already running; browsers have long been using it. AES-256 and SHA-256 remain secure: Grover halves the bits only.

## What it's good for

- **Simulating quantum systems**: molecules, materials. The original idea (Feynman, 1981), and probably the most useful.
- It can factorise numbers and solve the discrete logarithm.
- Searching and optimising get only *quadratically* faster. In practice, the overhead often eats up this gain.
- *Not*: databases, office, NP-complete problems (as far as one knows), "AI in general".

It's a special device, not a faster PC.

## Where it stands

**Noise** is the opponent: qubits lose their state in micro- to milliseconds, and each gate makes errors (0.1–1%). **Error correction** joins many physical into one *logical* qubit. Since about 2024, it has been shown that larger codes really make *fewer* errors: an important milestone. Kinds: superconducting (Google, IBM), trapped ions, neutral atoms, photons.

"Quantum advantage" has been shown for artificial problems. For something useful with a clear lead: be sceptical, and look for the best classical comparison.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Superposition | Combination of 0 and 1 with amplitudes |
| Interference | Amplitudes add up or cancel out |
| Entanglement | Common state that can't be divided |
| Decoherence | Loss through the environment |
| Physical / logical qubit | Real / error-corrected |
| NISQ | Today's small, noisy machines |
| Oracle | Black box to be questioned |
| BQP | What quantum computers solve efficiently |
| No-cloning | Unknown states can't be copied |

## Exercises

1. Why can't you copy a qubit in order to measure it more often?
2. How much memory does the simulation of 50 qubits need (16 bytes per amplitude)?
3. Extend the program: 3 entangled qubits (GHZ state).

<details><summary>Answers</summary>

1. Copying would be a linear operation with |0⟩→|00⟩ and |1⟩→|11⟩. Applied to a superposition, it gives an entangled state, and not two copies.
2. 2⁵⁰ × 16 B = 18 petabytes.
3. `h(0); cnot(0, 1); cnot(0, 2)`.

</details>

## Going deeper

- quantum.country, Matuschak and Nielsen: with built-in repetition.
- *Quantum Computing Since Democritus*, Scott Aaronson, and his blog as an antidote to press releases.
- *Quantum Computation and Quantum Information*, Nielsen and Chuang. The standard work.
