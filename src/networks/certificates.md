# Certificates by hand

The [TLS chapter](tls.md) explained why certificates exist. This one is practical: open a real one, run your own certificate authority, break things in the usual ways, and recognise each error. After it, "the cert is broken" is a problem with four or five possible causes, not a mystery.

A word on names first. People say **SSL certificate**, although SSL is dead. The precise name is **X.509 certificate**, and the same file works for TLS 1.2 and 1.3.

## What is inside

A certificate is a small signed form. These are its fields:

| Field | Says |
|---|---|
| Subject | Whom it is about |
| Subject public key | The key being vouched for |
| Issuer | Who signed it |
| Validity | Not before, not after |
| **Subject alternative name** (SAN) | The host names it is valid for. Browsers look *only* here, no longer at the subject |
| Basic constraints | Is this a CA, i.e. may its key sign others? |
| Key usage | What the key may do: sign, exchange keys, sign certificates |
| Extended key usage | For what purpose: server, client, signing code |
| Signature | The issuer's signature over everything above |

The *private* key is not in it. A certificate is public: every visitor gets a copy.

It is stored as **ASN.1 DER**, a format from the 1980s: type, length, content, nested. The following program opens a certificate that was made with the commands further down.

```python
import base64

PEM = """MIIBczCCASWgAwIBAgIUELJZMvMbjMB6fdCzj+bz1aZfFiowBQYDK2VwMBUxEzAR
BgNVBAMMCk15IFJvb3QgQ0EwHhcNMjYxMjI4MTAwNTQyWhcNMjcwMzI4MTAwNTQy
WjAUMRIwEAYDVQQDDAlzaG9wLnRlc3QwKjAFBgMrZXADIQCqTc2ovE4j/3O/uihd
n6QoL6FsV09Tu8YeWDW3LB2u4KOBhzCBhDAfBgNVHREEGDAWgglzaG9wLnRlc3SC
CWxvY2FsaG9zdDAMBgNVHRMBAf8EAjAAMBMGA1UdJQQMMAoGCCsGAQUFBwMBMB0G
A1UdDgQWBBRtsuXPB2NrX26MxuNprUV54d4dEzAfBgNVHSMEGDAWgBQfUNTVG4Nh
l3yE97HzaVdyOm4t5jAFBgMrZXADQQBOZ8+6TtmySjaI9TC1jzD0cgavVPywiqG/
BjFdHL5Rbw+LzMQiGuxmw5GP7dU2/cqCJfUfHiCgkqckt4VnFv0I"""

def items(data):
    """Split DER into (type, content)."""
    i = 0
    while i < len(data):
        kind, length = data[i], data[i + 1]
        i += 2
        if length & 0x80:                                     # long form: the next bytes hold the length
            n = length & 0x7F
            length = int.from_bytes(data[i:i + n], "big"); i += n
        yield kind, data[i:i + length]
        i += length

cert = list(items(base64.b64decode(PEM)))[0][1]
body, algorithm, signature = [c for _, c in items(cert)]
version, serial, _, issuer, validity, subject, key, extensions = [c for _, c in items(body)]

def name(n): return list(items(list(items(list(items(n))[0][1]))[0][1]))[1][1].decode()
print("issuer: ", name(issuer))
print("subject:", name(subject))
print("valid:  ", " to ".join(c.decode() for _, c in items(validity)))
print("public key:", list(items(key))[1][1][1:].hex()[:32] + "...")
for _, extension in items(list(items(extensions))[0][1]):
    parts = list(items(extension))
    if parts[0][1] == bytes([0x55, 0x1D, 0x11]):                # object id 2.5.29.17: alternative names
        names = list(items(parts[-1][1]))[0][1]
        print("names:  ", [c.decode() for _, c in items(names)])
print("signature:", len(signature) - 1, "bytes over the", len(body), "byte body")
```

```output
issuer:  My Root CA
subject: shop.test
valid:   261228100542Z to 270328100542Z
public key: aa4dcda8bc4e23ff73bfba285d9fa428...
names:   ['shop.test', 'localhost']
signature: 64 bytes over the 293 byte body
```

In daily life you use `openssl x509 -in site.crt -noout -text`.

## The files

Half of all certificate trouble is really trouble with files.

| File | Contains |
|---|---|
| **PEM** (`.pem`, often `.crt`, `.cer`) | Base64 between `-----BEGIN ...-----` lines. May hold several things in sequence |
| **DER** (`.der`, sometimes `.cer`) | The same in binary |
| `.key` | The private key, usually as PEM. Never commit, never mail |
| `.csr` | A request to a CA |
| **PKCS#12** (`.pfx`, `.p12`) | Certificate, chain and private key in one password-protected file. Windows and Java like it |
| `fullchain.pem` | Your certificate *followed by* the intermediates. This is what the server wants |

Look at the first line: `BEGIN CERTIFICATE`, `BEGIN PRIVATE KEY` or `BEGIN CERTIFICATE REQUEST` tells you more than the ending.

## Be your own CA

First comes the root. It signs itself, because nobody stands above it (**self-signed**):

```bash
openssl req -x509 -newkey ed25519 -nodes -keyout root.key -out root.crt -days 3650 \
  -subj "/CN=My Root CA" -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign"
```

Then the site: create a key and a **certificate signing request** (CSR). The private key stays with the site; the CA never sees it.

```bash
openssl req -newkey ed25519 -nodes -keyout site.key -out site.csr -subj "/CN=shop.test"
```

Now the CA decides what it vouches for, and signs:

```bash
printf 'subjectAltName=DNS:shop.test,DNS:localhost\nbasicConstraints=critical,CA:FALSE\nextendedKeyUsage=serverAuth\n' > site.ext
openssl x509 -req -in site.csr -CA root.crt -CAkey root.key -days 90 -extfile site.ext -out site.crt
```

And try it out:

```bash
openssl s_server -accept 8443 -cert site.crt -key site.key -www
```

In a second terminal: `curl --cacert root.crt https://localhost:8443/` answers. You have built the entire web trust system in small. The only difference from a public CA: its root is on your disk, and not in every browser.

(Ed25519 is fine for this experiment. For public websites use ECDSA P-256, since browsers do not accept Ed25519 certificates.)

## Break it

| Do this | You get | Meaning |
|---|---|---|
| Leave out `--cacert` | `unable to get local issuer certificate` | The chain does not end at a root you trust. In real life: unknown CA, *or* the server forgot its intermediate |
| Call it by another name | `no alternative certificate subject name matches` | The name is not in the SAN list |
| Sign with `-days 1`, wait | `certificate has expired` | Renewal. Or the *client's* clock is wrong |
| Combine `site.crt` with another key | `key values mismatch` when the server starts | Files from two different attempts |
| Sign another certificate with `site.key` | `invalid CA certificate` | `CA:FALSE` prevents every shop from being a CA. Without this check, each owner of a certificate could forge all others |

The order for finding faults: **name, dates, chain, key.**

```bash
openssl s_client -connect example.org:443 -servername example.org -showcerts </dev/null
```

shows what the server *really* sends. That is often not what is in the configuration, because it was never reloaded.

## Domain, organisation, extended

**DV** (domain validated): you control the domain. **OV**, **EV**: a person has also checked the company. Technically, the encryption is the same, and browsers no longer show a difference. DV is right for nearly everybody.

A **wildcard** (`*.example.org`) covers one level: `a.example.org`, not `a.b.example.org` and not `example.org`. Convenient, but one stolen key then affects everything.

## Revoking

A private key has been stolen. What happens now? In theory, the CA revokes the certificate:

- **CRL**: a signed list of revoked numbers. Gets long.
- **OCSP**: the client asks the CA about each certificate. Slow, and tells the CA who visits what. If the CA does not answer, most clients let it pass (*soft fail*), so an attacker only has to block the question. It is on its way out: Let's Encrypt switched its OCSP service off in 2025.
- Browsers today distribute compressed lists themselves.

The honest summary: revocation works poorly. That is why the industry is shortening the *lifetime* instead. The maximum for public certificates is being cut in steps, down to 47 days in 2029. Anyone who still renews by hand will have to stop.

## Renewal

**ACME** clients (`certbot`, `lego`, Caddy with it built in, `cert-manager` in Kubernetes) prove control of the name and fetch a new one:

- **HTTP-01**: put a file under `/.well-known/acme-challenge/`. Needs port 80 reachable from outside.
- **DNS-01**: put a TXT record in DNS. Also works for internal servers and wildcards, but the program needs a key for your DNS, which is powerful.

Three things that are forgotten: *reload* the server after renewing, *test* renewal now and not on day 60, and *monitor* the date from outside.

## Internal certificates

For `intranet.corp.example`, you have two choices. A public certificate through DNS-01 (simple; but the name appears in the public transparency logs). Or a private CA (`step-ca`, Vault, Active Directory), whose root must be on *every* device, phone and container. The second is where "works in the browser, fails in Python" comes from: many languages bring their *own* list of roots, and don't look at the system's.

A private root key is a master key to everything your company does in the browser. Keep it offline or in an **HSM** (hardware that never gives a key away), and sign daily with an intermediate.

## Jargon you can now read

| Term | Meaning |
|---|---|
| X.509 | The format of certificates |
| PEM, DER | Text form; binary form |
| PKCS#12, PFX | Certificate and key in one file |
| CSR | Request to be signed |
| SAN | The names a certificate is valid for |
| Leaf, intermediate, root | Your certificate; the working CA; the anchor of trust |
| Trust store, CA bundle | List of trusted roots |
| PKI | Everything needed to issue and check certificates |
| CRL, OCSP | List of revoked ones; asking about one |
| DV, OV, EV | Domain, organisation, extended checking |
| ACME, HTTP-01, DNS-01 | Automatic issuing; its two usual proofs |
| HSM | Device that keeps keys and never gives them out |

## Exercises

1. Build the CA above and reproduce the first three errors.
2. Add an intermediate CA. Then "forget" to send it. What does `curl` say, and what does it say if you send it?
3. A certificate works in Chrome but fails in your Java service. Name two causes.
4. Look up a domain you know at crt.sh. What do you learn about its internal systems?

<details><summary>Answers</summary>

2. Without: `unable to get local issuer certificate`. With `-cert_chain`: fine. The client needs the way from the leaf to the root, and only has the root.
3. Java has its own trust store, without your company's root. Or the server does not send the intermediate, which Chrome fetches or already knows.

</details>

## Going deeper

- "Everything you should know about certificates and PKI but are too afraid to ask" (Smallstep blog).
- *Bulletproof TLS and PKI*, Ivan Ristić.
- "A Layman's Guide to a Subset of ASN.1, BER, and DER", Burton Kaliski.
