# TLS and certificates

Your packets pass through devices of strangers. **TLS** (transport layer security, formerly SSL) makes a safe channel through them. HTTPS is HTTP inside TLS.

It promises three things:

- **Confidentiality**: nobody can read along.
- **Integrity**: nobody can change anything unnoticed.
- **Authenticity**: you are really talking to `bank.example`.

The third is the hardest. A perfectly encrypted line to a fraud is worth nothing.

This chapter shows how the parts fit together. How they work inside is in the security part.

## The ingredients

- **Symmetric encryption** (AES-GCM, ChaCha20-Poly1305): fast, but both sides need the same key.
- **Key exchange** (Diffie–Hellman over elliptic curves, X25519): two strangers agree on a secret although everybody is listening.
- **Signatures** (ECDSA, Ed25519, RSA): only the owner of a private key can sign, and everybody can check.
- **Certificates**: a signed statement, "this public key belongs to `bank.example`".

## The handshake in TLS 1.3

```text
client                                        server
  | ClientHello: random number,                  |
  |   supported algorithms, my DH half,          |
  |   name of the site (SNI)                     |
  | -------------------------------------------> |
  |                                              |  secret = my half + yours
  |   ServerHello: random number, my DH half     |
  |   {certificate}                              |  { } = already encrypted
  |   {signature over everything so far}         |
  |   {Finished}                                 |
  | <------------------------------------------- |
  |  secret = my half + yours                    |
  |  check certificate and signature             |
  | {Finished} {GET / ...}                       |
  | -------------------------------------------> |
```

This takes one RTT. The older TLS 1.2 needs two. Versions before that, and SSL, are insecure and switched off.

Why is the conversation signed? Without it, somebody in the middle could agree on one key with you and another with the server, and read everything (**man in the middle**). The signature shows that the owner of the certificate's key has seen exactly *this* conversation.

The keys for the exchange are created anew for each connection and thrown away. If the server's long-term key is stolen later, old recordings remain unreadable: **forward secrecy**.

Someone could record today and decrypt with a quantum computer in 20 years. So browsers and large servers already combine X25519 with a **post-quantum** method (ML-KEM).

## Who vouches for the certificate?

Your browser or operating system contains a list of about 150 **certificate authorities** (CAs) which it trusts. They sign, usually in a chain:

```text
root CA (in your browser)  signs  intermediate CA  signs  bank.example
```

The root's private key lies offline in a safe, and the intermediate does the daily work.

The browser checks: is each signature valid? Does the chain end at a known root? Does the name match? Has it expired? Has it been revoked?

How does the CA know that you own the domain? **Let's Encrypt** has done this automatically and for free since 2015 with the **ACME** protocol: "Put this value at this address on your site, or into your DNS." Certificates are valid for a short time (90 days or less, and the trend is downwards), so renewal must be automated.

**What the padlock says:** the connection to *this name* is safe. It does not say that the owner is honest. `bank-example-login.com` gets a certificate as well.

The weak spot: *each* CA can issue for *each* domain. In 2011 the Dutch CA DigiNotar was broken into, and false certificates for Google were used against users in Iran. The answer is **Certificate Transparency**: all certificates must be entered in public logs that cannot be changed (Merkle trees, from the algorithms part). The owner of a domain can see what has been issued for it. So can everybody else: host names in certificates are public.

What is inside a certificate, how to create one, run your own CA and find errors: [certificates in practice](certificates.md).

## What remains visible

IP addresses, amount and timing of data, and the site's name in the ClientHello (**SNI**), unless **Encrypted Client Hello** is in use. Not visible: path, headers, contents.

## Errors you will meet

| Message | Usual cause |
|---|---|
| certificate has expired | Renewal has failed. A classic, also at large companies |
| unable to get local issuer certificate | The server does not send the intermediate certificate. Browsers often help themselves, `curl` does not |
| hostname mismatch | The name is missing in the certificate (`www`!) |
| self-signed certificate | Nobody known vouches for it; or a company proxy is opening your traffic |

Never "solve" these with `verify=False` or `-k` in production. Then the connection is encrypted, but you do not know who is at the other end.

```bash
openssl s_client -connect example.org:443 -servername example.org </dev/null | openssl x509 -noout -subject -issuer -dates
```

For local development, `mkcert` creates your own CA on your own machine.

## Mutual TLS

Usually only the server identifies itself. With **mTLS** the client shows a certificate as well. It is common between services within a company (**service mesh**, "zero trust"): each service has an identity that does not depend on its place in the network.

## Where TLS ends

Often a load balancer decrypts (**TLS termination**) and passes the data on within the data centre. Is the inner network trustworthy? In 2013 it turned out that intelligence services were tapping lines *between* Google's data centres. Since then, the inner connections are commonly encrypted as well.

**HSTS** (a header) tells browsers: use only HTTPS for this site from now on. It protects against someone downgrading the first, unencrypted call.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Handshake | Agreement on algorithms and keys |
| Cipher suite | A combination of algorithms |
| CA, chain of trust | Who vouches; the chain to the root |
| CSR | Request to a CA for a signature |
| SAN, wildcard | List of names in a certificate; `*.example.com` |
| SNI | The site's name in the first message |
| Forward secrecy | Old recordings stay safe if the key is stolen later |
| MITM | Man in the middle |
| Pinning | Accept only this one key (risky if it must be changed) |
| mTLS | Both sides identify themselves |

## Exercises

1. Somebody records all traffic of a server and steals its private key a year later. What can they read with TLS 1.3?
2. Why does encryption without authentication not help against an active attacker?
3. Your company's proxy can read your HTTPS traffic. How is that possible without breaking TLS?
4. The certificate expires on Sunday at 3 a.m. What should have been in place?

<details><summary>Answers</summary>

1. Nothing from before (forward secrecy). But they can now pose as the server until the certificate is revoked or expires.
2. The attacker completes one handshake with you and one with the server, and passes everything on, decrypted in between.
3. A CA of the company is installed on your device, and the proxy issues certificates for each site on the fly.
4. Automatic renewal well before the end, *and* an independent monitor that warns when fewer than, say, 14 days are left.

</details>

## Going deeper

- "The Illustrated TLS 1.3 Connection" (website): every byte explained.
- *Bulletproof TLS and PKI*, Ivan Ristić.
- badssl.com, for testing what your client does with bad certificates.
