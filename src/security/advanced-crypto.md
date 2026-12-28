# Zero-knowledge, homomorphic encryption and secure computation

Some of the ideas in modern cryptography sound impossible. Prove that you know something without revealing it. Compute with data that you cannot see. This chapter shows that they are possible, and roughly how.

## Commitments

Play "rock, paper, scissors" over the phone. The one who speaks second wins. The solution: both first send `hash(choice + random)`, and then reveal both. The hash **binds** (you cannot change your mind) and **hides** (nobody sees it beforehand).

```python
import hashlib, secrets
def commit(choice):
    r = secrets.token_hex(16)
    return hashlib.sha256((choice + r).encode()).hexdigest(), r

c, r = commit("rock")                                       # send c now
print(hashlib.sha256(("rock" + r).encode()).hexdigest() == c)    # later: reveal choice and r
print(hashlib.sha256(("paper" + r).encode()).hexdigest() == c)   # cheating is noticed
```

```output
True
False
```

Why is the random value needed? There are only three choices; without it, the other side would try them all.

## Zero-knowledge proofs

**Convince somebody that a statement is true without revealing anything else.**

The classic image: a cave in the form of a ring, with a locked door at the back. You claim to have the key. I wait outside while you go in left or right. Then I call: "Come out on the left!" Without the key, you manage it half the time. After 20 rounds, your chance of having cheated is one in a million. And I have learned nothing about the key, and cannot convince anybody else either.

Three properties: **completeness** (honest people convince), **soundness** (cheats get caught), **zero knowledge** (nothing else leaks).

Schnorr's protocol does this for "I know \\( x \\) with \\( y = g^x \\)":

```python
import secrets
p, q, g = 2039, 1019, 4                 # toy numbers: g has order q modulo p
x = secrets.randbelow(q); y = pow(g, x, p)      # x is secret, y is public

def round_(knows_secret):
    r = secrets.randbelow(q)
    t = pow(g, r, p)                    # 1. prover: commitment
    c = secrets.randbelow(q)            # 2. verifier: random question
    s = (r + c * x) % q if knows_secret else secrets.randbelow(q)   # 3. prover: answer
    return pow(g, s, p) == t * pow(y, c, p) % p                     # check

print(all(round_(True) for _ in range(100)))
print(sum(round_(False) for _ in range(100)) < 5)
```

```output
True
True
```

Why is nothing revealed? The random \\( r \\) covers \\( x \\) in \\( s \\), like a one-time pad. If the question comes from a hash of the previous messages instead of from a person, no conversation is necessary (**Fiat–Shamir**), and you have a signature. Ed25519 is precisely that.

**General proofs.** Any statement in NP can be proven like this: "I have run this program with a secret input, and out came 7." The program is translated into equations over polynomials, and if they are wrong, they are wrong almost *everywhere*, so checking at one random place is enough.

- **zk-SNARK**: proofs of a few hundred bytes, checked in milliseconds. Some kinds need a **trusted setup**.
- **zk-STARK**: larger, without that setup, and only hashes underneath.

Used for: blockchains (thousands of transactions, one proof), "I am over 18" without a date of birth, proof that a computation in the cloud was done right. *Producing* a proof costs thousands to a million times more than the computation itself.

## Secret sharing

Divide a key among 5 people so that any 3 can restore it, and 2 learn *nothing*.

**Shamir's idea**: a parabola is determined by 3 points. Choose a random parabola that has the secret at \\( x=0 \\), and give everyone one point.

```python
import secrets
P = 2**127 - 1                                             # a prime

def split(secret, need, total):
    coeff = [secret] + [secrets.randbelow(P) for _ in range(need - 1)]
    return [(x, sum(c * pow(x, i, P) for i, c in enumerate(coeff)) % P) for x in range(1, total + 1)]

def join(shares):                                          # Lagrange interpolation at x = 0
    total = 0
    for i, (xi, yi) in enumerate(shares):
        top = bottom = 1
        for j, (xj, _) in enumerate(shares):
            if i != j: top, bottom = top * -xj % P, bottom * (xi - xj) % P
        total += yi * top * pow(bottom, -1, P)
    return total % P

shares = split(42_000, need=3, total=5)
print(join(shares[:3]), join([shares[4], shares[0], shares[2]]))
print(join(shares[:2]) == 42_000)
```

```output
42000 42000
False
```

Through two points pass infinitely many parabolas, one for each possible secret.

**Threshold signatures** go one step further: 3 of 5 sign together, without the key ever existing in one place.

## Secure multi-party computation

Three colleagues want to know their average salary, and nobody wants to say their own. Each splits their salary into three random pieces that add up to it, and gives one to each. Each adds the pieces received and announces the sum. The total is right, and nobody has learned anything.

Addition is easy. Multiplication needs messages between the parties. With both you can compute *anything* (**MPC**). **Garbled circuits** do the same for two parties with encrypted truth tables. Used in practice for auctions, for keys distributed over several machines, and for private set intersection ("which of my contacts are also here?").

## Homomorphic encryption

Computing with encrypted data. The textbook RSA had one half: \\( E(a) \cdot E(b) = E(ab) \\). **Fully homomorphic encryption** (FHE) can do both addition and multiplication, and so everything. Craig Gentry found the first construction in 2009.

Ciphertexts contain a little **noise**, which grows with each operation. If it gets too large, the result is lost. The trick is **bootstrapping**: perform the decryption *inside* the encryption, and get a fresh ciphertext with little noise.

Costs: thousands to a hundred thousand times slower than computing in the clear. It is used for small things: private lookups, simple statistics.

## Differential privacy

A different question: publish statistics about people without revealing anything about any *single* one. Removing names is not enough. In 2006, people were identified in "anonymous" film ratings by comparing them with public ones.

**Differential privacy**: add random noise, so that the result looks nearly the same with or without you. The parameter \\( \varepsilon \\) measures how much is revealed. Each query uses up some of the budget. Used by the US census, Apple and Google.

The simplest form is an old trick from surveys. "Have you ever …?" Toss a coin. Heads: tell the truth. Tails: toss again, and answer by that. Everyone can deny everything, and the total can still be computed.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Commitment | Fixing something without showing it |
| Prover, verifier, witness | Proves; checks; the secret |
| SNARK, STARK | Short general proofs |
| Fiat–Shamir | Replacing questions with a hash |
| Secret sharing, threshold | Splitting; how many are needed |
| MPC | Computing jointly without showing the inputs |
| FHE, bootstrapping | Computing on encrypted data; refreshing |
| Differential privacy, epsilon | Statistics with noise; the measure for it |
| Private information retrieval | Asking a database without it knowing what for |

## Exercises

1. What is the average with the coin trick: 1000 people, 400 say yes. How many really have?
2. Which technique fits: (a) an emergency key for the company, held by the board; (b) a hospital lets a cloud compute on patient data; (c) proof of age?
3. In Schnorr's protocol, somebody uses the same \\( r \\) twice. What happens?

<details><summary>Answers</summary>

1. Half answer at random: 250 yes. Of the other 500 truthful ones, 150 said yes, so 30%.
2. (a) secret sharing. (b) FHE, or confidential computing as a cheaper solution. (c) zero-knowledge proof on a signed document.
3. Two equations with two unknowns: \\( x = (s_1 - s_2)/(c_1 - c_2) \\). The secret is known. This was the error in the PlayStation 3.

</details>

## Going deeper

- *Proofs, Arguments, and Zero-Knowledge*, Justin Thaler. Free online.
- "Computing Arbitrary Functions of Encrypted Data", Craig Gentry: readable, with the analogy of a jeweller.
- *The Algorithmic Foundations of Differential Privacy*, Dwork and Roth. Free online.
