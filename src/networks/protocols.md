# Email, SSH, file transfer and other everyday protocols

Not everything is HTTP. Some protocols are 40 years old and still carry the working day of the world. They're worth knowing for two reasons: you *will* have to find out one day why a mail does not arrive, and they show what happens when a design from a friendly time meets an unfriendly one.

## Email

Four machines are involved, not two:

```text
Ada's mail app --submission--> ada.example's server --SMTP--> ben.example's server <--IMAP-- Ben's mail app
                                                     ^ found through the MX record in DNS
```

- **SMTP** *sends*, from server to server (port 25), and from your app to your server (587 or 465, with login).
- **IMAP** *reads* a mailbox that stays on the server, so all your devices see the same. (**POP3** downloads and deletes; nearly gone.)

SMTP is a conversation in plain text:

```text
S: 220 mx.ben.example ready
C: EHLO mail.ada.example
C: MAIL FROM:<ada@ada.example>          <- envelope: where errors go back to
C: RCPT TO:<ben@ben.example>
C: DATA
C: From: "Your Bank" <service@bank.example>     <- letterhead: what Ben sees. Anyone may write anything
C: Subject: Hello
C:
C: Text.
C: .
S: 250 queued
```

There are two senders, as with a paper letter: one on the *envelope* and one on the *letterhead*. Neither was ever checked. So forging email was trivial, and three additions repair it, all through DNS:

- **SPF**: "mail from my domain comes only from these IP addresses." Checks the envelope. Breaks when mail is forwarded.
- **DKIM**: the sending server *signs* the mail, and the public key is in DNS. Survives forwarding, as long as nobody changes the mail.
- **DMARC**: the name on the *letterhead* must match what SPF or DKIM has proven, and says what happens otherwise: `none`, `quarantine`, `reject`. And send me reports.

```python
def domain(address): return address.rsplit("@", 1)[1]

dns = {
    "bank.example":  {"spf": {"192.0.2.10"}, "dkim": "bank-key", "dmarc": "reject"},
    "spam.example":  {"spf": {"203.0.113.9"}, "dkim": "spam-key", "dmarc": "none"},
}
def receive(ip, envelope, letterhead, signed_by=None, key=None):
    spf = ip in dns.get(domain(envelope), {}).get("spf", ())
    dkim = signed_by in dns and dns[signed_by]["dkim"] == key
    shown = domain(letterhead)
    aligned = spf and domain(envelope) == shown or dkim and signed_by == shown
    result = "deliver" if aligned else dns[shown]["dmarc"]
    return f"SPF {'pass' if spf else 'fail'}, DKIM {'pass' if dkim else 'none'} -> {result}"

print("real mail:       ", receive("192.0.2.10", "news@bank.example", "news@bank.example", "bank.example", "bank-key"))
print("crude forgery:   ", receive("203.0.113.9", "x@bank.example", "service@bank.example"))
print("clever forgery:  ", receive("203.0.113.9", "x@spam.example", "service@bank.example", "spam.example", "spam-key"))
print("forwarded as is:  ", receive("198.51.100.7", "news@bank.example", "news@bank.example", "bank.example", "bank-key"))
```

```output
real mail:        SPF pass, DKIM pass -> deliver
crude forgery:    SPF fail, DKIM none -> reject
clever forgery:   SPF pass, DKIM pass -> reject
forwarded as is:   SPF fail, DKIM pass -> deliver
```

The third line is the reason for DMARC: SPF and DKIM both *pass*, for the wrong domain. Nobody but the machine notices.

The last line is only this friendly because the mail was forwarded *unchanged*. **Mailing lists** usually add a footer or `[list]` to the subject. That breaks the DKIM signature, and with a strict DMARC rule the mail is refused. This is why many lists now write their own address into the sender line.

**If your application sends mail**: use a service, unless mail is your business. The reputation of an IP address takes months to build up. Set SPF, DKIM and DMARC. Treat bounces: anyone who keeps writing to dead addresses is regarded as a spammer. Separate the domain for password resets from the one for advertising.

"250 queued" only means *accepted*. SMTP repeats for days, so a mail can arrive late, twice, or never. Never build on it arriving.

## SSH

SSH gives you a safe terminal on a remote machine. It replaced Telnet, which sent passwords in plain text.

Its trust works differently from TLS, without any CA: at the first contact you see a fingerprint and say yes, and from then on the key must be the same (**trust on first use**). "REMOTE HOST IDENTIFICATION HAS CHANGED" means: new machine at this address, *or* someone in between. Find out which before you delete the line.

You identify yourself with a **key** instead of a password:

```bash
ssh-keygen -t ed25519
ssh-copy-id user@server
```

The private key never leaves your machine: your computer signs data that contain the number of this very session. So the signature proves that you have the key, and is worthless in any other connection.

What few people use, although it's the best part:

- `~/.ssh/config`: names, users and ports for your machines.
- **Tunnel**: `ssh -L 5433:localhost:5432 server` makes the server's database appear on your port 5433.
- **Jump host**: `ssh -J bastion internal` reaches a machine through another.
- `scp`, `sftp`, `rsync` and Git run through it.

On servers: switch off password login. Every public address is tried out within minutes.

With 500 servers and 80 people, `authorized_keys` files become unmanageable. **SSH certificates** solve it: a CA signs keys valid for eight hours.

## Moving files

- **FTP** (1971): passwords in plain text, and a second connection for data which quarrels with every firewall. Use something else.
- **SFTP** transfers files inside SSH. Despite its name, not related to FTP. Common between companies.
- **rsync**: sends only the *changed parts* of files. It finds them with a **rolling hash**, which can slide along by one byte without starting anew (Rabin–Karp, from the strings chapter).
- **SMB** (Windows shares) and **NFS** (Unix): a remote disk that looks local. Until the network is gone, and every program that touches it hangs.
- **S3** has become the usual way for programs.
- **BitTorrent**: everyone who downloads also uploads pieces. The more want it, the faster it gets. Pieces are checked by hash, so strangers can help.

## Time

**NTP** sets clocks to a few milliseconds over the internet. It measures the round trip and assumes both directions take equally long. Without correct clocks, certificates, tokens, logs and TOTP codes fail in confusing ways. *First suspicion with strange authentication errors: the clock.*

## Watching devices

**SNMP** asks routers, printers and UPSs for numbers (traffic per port, temperature, toner). **Syslog** collects messages. A newer way is streaming telemetry.

## Bluetooth and other short distances

**Bluetooth Low Energy**: a device announces itself, and a phone reads its *characteristics* (small named values). For heart-rate belts and thermometers. **NFC**: a few centimetres, for paying. **UWB**: measures distances to within 10 cm. **Zigbee, Thread**: a mesh of light bulbs, each passing messages on.

## Reading an unknown protocol

Four questions open up almost any of them: How does a message end (length, separator, closing)? Who speaks first? How does one side prove who it is? What happens if a message is lost? Then `tcpdump` or Wireshark, and look at a real conversation.

## Jargon you can now read

| Term | Meaning |
|---|---|
| MTA, MUA | Mail server; mail program |
| MX record | Which server receives a domain's mail |
| SPF, DKIM, DMARC | Allowed senders; signature; rule and alignment |
| Bounce, deliverability | Returned mail; whether you land in the inbox |
| Greylisting | "Try later": spammers don't |
| TOFU | Trust on first use |
| Bastion, jump host | The one door to an internal network |
| Port forwarding, tunnel | Carrying another connection inside |
| Stratum | Distance from an exact clock |
| Seeder, swarm | Who has everything; all who take part |
| BLE, NFC, UWB | Economical Bluetooth; touching distance; measuring distance |

## Exercises

1. Look at the source of a mail you received ("show original"). Find the `Received` lines and read them from bottom to top. What did SPF, DKIM and DMARC say?
2. `dig TXT _dmarc.google.com`, then the same for your employer. What does the policy say?
3. Your password-reset mails land in spam only at one provider. Name three things you would check.
4. Use an SSH tunnel to reach a web server that only listens on `localhost`.

<details><summary>Answers</summary>

3. The DMARC report or headers of a test mail (alignment!); whether the sending address is on a blocklist, or shared with advertising; complaints and bounces in the provider's postmaster tools.

</details>

## Going deeper

- learndmarc.com: watch a mail being checked, step by step.
- *SSH Mastery*, Michael W. Lucas.
- RFC 5321 (SMTP). Quite readable.
- "The rsync algorithm", Tridgell and Mackerras.
