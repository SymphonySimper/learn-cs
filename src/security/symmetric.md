# Symmetric cryptography and hashing

**Symmetric** means that the same key locks and unlocks. This chapter builds up from a perfect but useless cipher to the ones that protect everything today.

First the most important rule: **don't build your own cryptography for real use.** What follows is for understanding. Things that look right and pass all tests can be entirely broken.

## The perfect cipher

XOR each bit of the message with one random bit of a key as long as the message. This **one-time pad** is provably unbreakable: for each possible message there is a key that fits, so the ciphertext tells nothing.

The catch: the key is as long as the message, and may be used **only once**. If you use it twice, XOR of both ciphertexts gives the XOR of both messages, and the key is gone:

```python
def xor(a, b): return bytes(x ^ y for x, y in zip(a, b))

key = bytes([0x3a, 0x91, 0x5c, 0x07, 0xee, 0x42, 0xb8, 0x6d, 0x11, 0xc9, 0x70])
c1 = xor(b"attack dawn", key)
c2 = xor(b"retreat now", key)
print(c1.hex())
print(xor(c1, c2) == xor(b"attack dawn", b"retreat now"))
print(xor(xor(c1, c2), b"attack dawn"))      # guess one message, get the other
```

```output
5be528668d29980970be1e
True
b'retreat now'
```

## Stream ciphers

So take a *short* key, and stretch it into an endless stream that looks random. This is **ChaCha20**. The input is key, **nonce** ("number used once") and a counter, and the output is a block of 64 pseudorandom bytes.

The nonce makes each message's stream different. It need not be secret, but **must never be repeated with the same key**. Otherwise you have the program above.

## Block ciphers

**AES** scrambles blocks of 16 bytes in 10 to 14 rounds: substitute bytes, shift rows, mix columns, XOR in a part of the key. Claude Shannon's two ideas are behind it: **confusion** (complicated relation between key and result) and **diffusion** (each input bit influences all output bits). CPUs have instructions for it.

A block cipher alone encrypts only 16 bytes. For more, you need a **mode**:

- **ECB**: every block is encrypted by itself. Wrong! Equal blocks give equal results, so patterns stay visible (search for "ECB penguin").
- **CTR**: encrypt a counter and use the result as a stream.
- **GCM**: CTR plus a check for changes. This is the standard today.

## Encryption alone is not enough

With a stream cipher, an attacker can flip bits without knowing the key. If the plaintext says `pay 100`, and they know the position, XOR turns it into `pay 900`. Encryption hides; it does not protect against *change*.

So one uses **AEAD** (authenticated encryption with associated data): encrypt and add a **tag**. If even one bit has changed, decryption refuses. **AES-GCM** and **ChaCha20-Poly1305** are the ones to use. The "associated data" is not encrypted but protected, such as a message's header.

## Hash functions

A **cryptographic hash** makes a fingerprint of fixed length from any data. Three requirements:

- **Preimage resistance**: nobody finds an input for a given hash.
- **Second preimage**: nobody finds another input with the same hash as this one.
- **Collision resistance**: nobody finds *any* two inputs with the same hash.

Because of the birthday paradox, finding a collision for \\( n \\) bits takes only about \\( 2^{n/2} \\) attempts. So 256 bits give 128 bits of security.

- **SHA-256**, **SHA-3** and **BLAKE3** are good.
- **MD5**, **SHA-1**: broken for collisions. In 2017, Google showed two different PDFs with the same SHA-1.

Used for: integrity of downloads, Git, Merkle trees, signatures, deduplication.

## MAC: a hash with a key

Anyone can compute a hash. If you want to know whether a message is from someone who knows the key, you need a **MAC** (message authentication code). `hash(key + message)` seems obvious, and is wrong with SHA-256: an attacker can *append* to it (**length extension**). **HMAC** does it right.

```python
import hmac, hashlib, secrets

key = secrets.token_bytes(32)
message = b"user=ada&role=reader"
tag = hmac.new(key, message, hashlib.sha256).digest()

def check(message, tag):
    expected = hmac.new(key, message, hashlib.sha256).digest()
    return hmac.compare_digest(expected, tag)          # always takes equally long

print(check(message, tag), check(b"user=ada&role=admin", tag))
print(hashlib.sha256(b"cat").hexdigest()[:16], hashlib.sha256(b"cau").hexdigest()[:16])
```

```output
True False
77af778b51abd4a3 bbcfcbdecdfec348
```

`compare_digest` instead of `==`: an ordinary comparison stops at the first difference. From the time it takes, one could guess the tag byte by byte (**timing attack**).

## Passwords are different

Passwords have little randomness. If a database of `sha256(password)` is stolen, a graphics card tries billions per second. So:

- **Salt**: a random value for each user, stored next to it. Prepared tables become useless, and equal passwords look different.
- **Slow on purpose, and hungry for memory**: **Argon2id**, scrypt, bcrypt. 100 ms per attempt does not bother the user, and ruins the attacker.
- **Pepper** (optional): an additional secret that is not in the database.

```python
import hashlib, secrets, time
salt = secrets.token_bytes(16)
begin = time.perf_counter()
h = hashlib.scrypt(b"correct horse", salt=salt, n=2**14, r=8, p=1)
slow = time.perf_counter() - begin
begin = time.perf_counter()
for _ in range(1000): hashlib.sha256(b"correct horse").digest()
fast = (time.perf_counter() - begin) / 1000
print(f"scrypt {slow*1e3:.0f} ms, sha256 {fast*1e6:.1f} us")
```

```text,sample
scrypt 34 ms, sha256 0.3 us
```

To derive several keys from one *strong* secret, use a **KDF** such as **HKDF**. It is fast, since nothing has to be protected from guessing.

## Randomness

All keys depend on it. Use the operating system's generator (`getrandom`, `secrets` in Python, `rand::rngs::OsRng` in Rust). Never `random()` or `rand()`, which can be predicted from some outputs. Never the time as a seed.

In 2008 it turned out that Debian's OpenSSL had for two years generated only 32,768 different keys per kind and size, because somebody had removed a line that caused a warning.

## What to use

| Need | Take |
|---|---|
| Encrypt data | libsodium `secretbox`, or AES-GCM / ChaCha20-Poly1305 from a known library |
| Encrypt files | `age` |
| Fingerprint | SHA-256, BLAKE3 |
| Message from someone with the key | HMAC-SHA-256 |
| Store passwords | Argon2id |
| Transport | TLS |

## Jargon you can now read

| Term | Meaning |
|---|---|
| Plaintext, ciphertext | Before and after encryption |
| Nonce, IV | Must differ for each message |
| Mode of operation | How a block cipher handles long data |
| AEAD | Encryption with protection against change |
| MAC, tag | Proof of origin with a shared key |
| Salt, pepper | Random and public; secret |
| KDF | Makes keys out of a secret |
| CSPRNG | Random generator for cryptography |
| Brute force, dictionary, rainbow table | Try all; try likely ones; prepared table |
| 128-bit security | An attack needs about 2¹²⁸ steps |

## Exercises

1. How long does it take to try \\( 2^{128} \\) keys at \\( 10^{18} \\) per second?
2. Why does a salt not have to be secret?
3. A service sends you your old password by mail. What do you learn?
4. AES-GCM has a nonce of 96 bits. Somebody chooses it at random. When does it become critical?

<details><summary>Answers</summary>

1. \\( 3.4 \times 10^{20} \\) seconds, about \\( 10^{13} \\) years.
2. Its purpose is that one attempt cannot be used against all users at once. That holds even if the attacker knows it.
3. That it is stored in readable form (or reversibly). Leave, and use that password nowhere else.
4. Birthday paradox: at about 2⁴⁸ messages a repeat becomes likely. The recommendation is at most 2³² per key. With XChaCha20 (192 bits), random nonces are harmless.

</details>

## Going deeper

- *Serious Cryptography*, Jean-Philippe Aumasson. The best start.
- cryptopals.com: exercises in which you break bad cryptography yourself. Highly recommended.
- *Cryptography I*, Dan Boneh (free online course).
