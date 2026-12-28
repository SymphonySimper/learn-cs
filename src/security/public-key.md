# Public-key cryptography

Symmetric encryption has a chicken-and-egg problem: how do two people who have never met agree on a key while everybody is listening? Until 1976 it was considered impossible. This chapter uses the number theory from the maths part.

## One-way functions

Some calculations are easy in one direction and practically impossible in the other.

- Multiplying two primes: microseconds. Splitting the product (**factoring**) with 600 digits: no known way.
- Computing \\( g^x \bmod p \\) is fast. Finding \\( x \\) from the result (**discrete logarithm**): no known way.

No one has *proved* that these are hard. Everything rests on decades of failed attempts by clever people.

## Diffie–Hellman

Two numbers are public: a prime \\( p \\) and a number \\( g \\).

1. Alice chooses a secret \\( a \\) and sends \\( A = g^a \bmod p \\).
2. Bob chooses a secret \\( b \\) and sends \\( B = g^b \bmod p \\).
3. Alice computes \\( B^a \\), Bob computes \\( A^b \\). Both get \\( g^{ab} \bmod p \\).

A listener knows \\( g, p, A, B \\), but would need a discrete logarithm.

```python
import secrets
p = 2**255 - 19                        # a known prime (real use needs a specially chosen group)
g = 2
a, b = secrets.randbelow(p), secrets.randbelow(p)
A, B = pow(g, a, p), pow(g, b, p)      # these two travel in public
print(pow(B, a, p) == pow(A, b, p))
```

```output
True
```

**Who** is at the other end remains open. A man in the middle can do the exchange with both. That needs signatures, as you saw at TLS.

## RSA

Rivest, Shamir and Adleman published it in 1977. Two keys: a public one to lock, a private one to open.

1. Choose large primes \\( p, q \\). Let \\( n = pq \\).
2. Choose \\( e \\) (usually 65537), and compute \\( d \\) with \\( ed \equiv 1 \pmod{(p-1)(q-1)} \\).
3. Public: \\( (n, e) \\). Private: \\( d \\).
4. Encrypt: \\( c = m^e \bmod n \\). Decrypt: \\( m = c^d \bmod n \\).

By Euler's theorem, \\( m^{ed} \equiv m \\). And anyone who knows only \\( n \\) would have to factor it to find \\( d \\).

```python
p, q, e = 61, 53, 17
n, d = p * q, pow(e, -1, (p - 1) * (q - 1))
m = 65
c = pow(m, e, n)
print("public", (n, e), "private", d)
print("cipher", c, "decrypted", pow(c, d, n))
signature = pow(m, d, n)               # the other way round: only the owner can do this
print("signature valid:", pow(signature, e, n) == m)
print("multiplies:", pow(2, e, n) * pow(3, e, n) % n == pow(6, e, n))
```

```output
public (3233, 17) private 2753
cipher 2790 decrypted 65
signature valid: True
multiplies: True
```

The last line shows why this **textbook RSA** is unsafe: from ciphertexts one can compute others. And equal messages give equal results. Real RSA needs **padding** with randomness (OAEP for encrypting, PSS for signing). Errors in padding have been causing attacks since 1998 (Bleichenbacher). This is another reason to take libraries.

## Elliptic curves

The points on a curve \\( y^2 = x^3 + ax + b \\) (modulo a prime) can be "added": draw a line through two points, take the third intersection, mirror it. Repeating the addition, \\( Q = kP \\), is easy. Finding \\( k \\) from \\( P \\) and \\( Q \\) is harder than a normal discrete logarithm.

```python
p, a, b = 97, 2, 3                     # y^2 = x^3 + 2x + 3 (mod 97), a toy
def add(P, Q):
    if P is None: return Q
    if Q is None: return P
    (x1, y1), (x2, y2) = P, Q
    if x1 == x2 and (y1 + y2) % p == 0: return None          # "infinity", the zero
    if P == Q: s = (3 * x1 * x1 + a) * pow(2 * y1, -1, p)
    else:      s = (y2 - y1) * pow(x2 - x1, -1, p)
    x = (s * s - x1 - x2) % p
    return x, (s * (x1 - x) - y1) % p
def mul(k, P):
    R = None
    while k:
        if k & 1: R = add(R, P)
        P = add(P, P); k >>= 1
    return R

G = (91, 58)                       # its multiples reach 50 points
alice, bob = 21, 33
print(mul(alice, G), mul(bob, G))
print(mul(alice, mul(bob, G)) == mul(bob, mul(alice, G)))
```

```output
(38, 7) (27, 90)
True
```

Keys are smaller for the same security: 256 bits instead of 3072 with RSA. And everything is faster. **X25519** for key exchange and **Ed25519** for signatures are today's standard choice.

## Signatures

Sign the *hash* of the message with the private key. Everybody checks with the public one.

- **Difference from a MAC**: with a MAC, both sides have the same key, so either could have made it. A signature proves to third parties who it was.
- **ECDSA** needs a random number for each signature. If it repeats, the private key can be computed. That is how the PlayStation 3 fell in 2010. **Ed25519** derives it from the message and avoids the trap.

Used in: certificates, software updates, Git commits, SSH, passkeys, cryptocurrencies.

## Hybrid encryption

Public-key operations are thousands of times slower than AES, and take only short messages. So in practice always both: public-key methods to agree on a key, and AES or ChaCha20 for the data.

**Secure messengers** (the Signal protocol) go further. They renew the key with *every* message (**double ratchet**). If a key is stolen, earlier messages stay safe, and later ones become safe again.

## Trust

Mathematics protects the *key*. It does not say to whom the key belongs. Solutions:

- **Certificate authorities** (TLS).
- **Trust on first use**, TOFU: SSH asks once, and warns if the key changes.
- **Comparing in person**: you both look at the security number in Signal.

## Quantum computers

**Shor's algorithm** would factor and compute discrete logarithms quickly. RSA, Diffie–Hellman and elliptic curves would all be gone. No machine can do this today. But recorded traffic can wait.

The successors rest on other problems, mostly **lattices** (find the nearest grid point in a space of several hundred dimensions): **ML-KEM** (key exchange) and **ML-DSA** (signatures), standardised in 2024. Their keys are larger, about 1 KB. They are being used together with the old ones, in case the new ones turn out to have a flaw.

Symmetric methods suffer little: Grover's algorithm halves the exponent, so AES-256 remains safe.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Asymmetric, key pair | Public and private key |
| DH, ECDH | Agree on a shared secret in public |
| Ephemeral key | Used once, thrown away: forward secrecy |
| Textbook RSA | Without padding; insecure |
| Curve25519, P-256 | Common curves |
| PKI | Infrastructure of certificates |
| Non-repudiation | The signer cannot deny it |
| HSM, TPM, Secure Enclave | Hardware that uses a key but never hands it out |
| Post-quantum | Safe also against quantum computers |

## Exercises

1. Break the toy RSA above, knowing only \\( n = 3233 \\) and \\( e = 17 \\).
2. You want to send a file to Bob so that only he can read it and he knows that it is from you. Which keys do you use for what?
3. Why do you sign the hash rather than the message?

<details><summary>Answers</summary>

1. Try dividing: 3233 = 53 · 61, and so \\( d = 17^{-1} \bmod 3120 = 2753 \\).
2. Encrypt for Bob's public key (hybrid), and sign with your private key. The recipient's name should be inside what is signed, or else Bob could pass it on as if it were addressed to somebody else.
3. The methods take only short inputs, it is faster, and it destroys the multiplicative structure that attacks on textbook RSA use.

</details>

## Going deeper

- *Serious Cryptography*, chapters 9–14.
- "Twenty Years of Attacks on the RSA Cryptosystem", Dan Boneh.
- *A Graduate Course in Applied Cryptography*, Boneh and Shoup. Free online, for the theory.
