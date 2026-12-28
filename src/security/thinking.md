# Thinking like an attacker

Ordinary engineering asks: does it work? Security asks: what happens if somebody *wants* it to go wrong? Your program must work for every input, and the attacker needs only one that does not.

Everything in this part is for defending your own systems. Try attacks only on machines that belong to you, or for which you have written permission. There are many practice environments made for this, named at the end of the chapters.

## What are we protecting?

The three goals, **CIA**:

- **Confidentiality**: only authorised people read it.
- **Integrity**: nobody changes it unnoticed.
- **Availability**: it is there when needed.

They conflict. A computer in a sealed bunker is confidential and not available. Then there are **authenticity** (who is it from?) and **accountability** (who did this?).

## Threat modelling

"Is it secure?" cannot be answered. "Secure against *whom*, for *what*?" can. Four questions, before you build:

1. **What are we building?** Draw the parts and the data flows.
2. **What can go wrong?** Go along every arrow.
3. **What do we do about it?** Prevent, reduce, shift, or consciously accept.
4. **Did we do it well?**

For the second question, **STRIDE** helps:

| | Threat | Violates |
|---|---|---|
| S | Spoofing: pretend to be someone else | authenticity |
| T | Tampering: change data | integrity |
| R | Repudiation: "that wasn't me" | accountability |
| I | Information disclosure | confidentiality |
| D | Denial of service | availability |
| E | Elevation of privilege | authorisation |

Think about realistic attackers: bots that try known holes at every address; criminals who want money; insiders; and states. Most of us have to deal with the first two. For them, updates, strong authentication and backups matter more than anything exotic.

## Trust boundaries

A **trust boundary** is any place where data passes from someone you trust less to someone you trust more: browser to server, user program to kernel, internet to company network, file to parser.

The core rule: **check everything at the boundary, on the trusted side.** A check in the browser is a convenience for the user, not security, since the attacker does not use your browser.

Nearly every classic hole is **data that becomes code** at a boundary:

| Hole | Data is taken for |
|---|---|
| SQL injection | SQL |
| Cross-site scripting | HTML and JavaScript |
| Command injection | shell commands |
| Buffer overflow | return addresses, machine code |
| Prompt injection | instructions to a language model |

And nearly always, the best cure is the same: don't clean the data, but keep code and data in **separate channels** (parameters rather than string assembly).

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.executescript("CREATE TABLE users(name, secret); "
                 "INSERT INTO users VALUES ('ada','engine'),('bob','gold');")

entered = "nobody' OR '1'='1"
unsafe = f"SELECT secret FROM users WHERE name = '{entered}'"
print(unsafe)
print("assembled:", db.execute(unsafe).fetchall())
print("parameter:", db.execute("SELECT secret FROM users WHERE name = ?", (entered,)).fetchall())
```

```output
SELECT secret FROM users WHERE name = 'nobody' OR '1'='1'
assembled: [('engine',), ('gold',)]
parameter: []
```

## Principles that last

Saltzer and Schroeder wrote most of these down in 1975:

- **Least privilege**: everyone and everything gets only the rights it needs. If the web server is taken over, it should not be able to delete backups.
- **Fail safe defaults**: forbidden unless allowed. Use a list of what is allowed, not a list of what is forbidden.
- **Economy of mechanism**: keep it small and simple. What nobody understands, nobody can check.
- **Complete mediation**: check *every* access, not only the first.
- **Open design**: the security must not depend on the secrecy of the design, only on the key (**Kerckhoffs's principle**).
- **Defence in depth**: several layers, so that one failure is not the end.
- **Psychological acceptability**: if the safe way is a nuisance, people go round it.

## People

Most break-ins begin with a person: **phishing**, a stolen password, a call "from the IT department". Training helps a little. Technology in which the mistake is impossible helps a lot: a passkey cannot be typed into a false site.

So don't ask "who was so stupid?" but "why was one click enough?"

## How attacks proceed

1. **Reconnaissance**: what is running there? Which versions?
2. **Entry**: phishing, a known hole, a leaked password.
3. **Persistence**: the attacker makes sure to come back after a restart.
4. **Privilege escalation**: the attacker goes from a normal user to administrator.
5. **Lateral movement**: on to other machines.
6. **Goal**: copy data, encrypt it, extort money.

The defender can interrupt at *each* step. So it is worth making not only the entrance strong but the way after it long and noisy.

## Handling holes

- **CVE**: a public number for a known hole. **CVSS**: its severity, 0–10. Whether it is *being exploited* is often the more important question.
- **Zero-day**: exploited before there is a fix.
- **Responsible disclosure**: tell the maker first, publish after a set time (often 90 days).
- **Patch gap**: after the fix is published, attackers compare old and new and find the hole. So update quickly.

If you build something: put a `security.txt` or a contact on your site, and be friendly to those who report.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Threat model | Who, what, how; and what we accept |
| Attack surface | Everything an attacker can touch |
| Vulnerability, exploit, payload | Hole; the way to use it; what is then done |
| Blast radius | How much is lost if one part falls |
| Defence in depth | Several layers |
| Red team / blue team | Attackers and defenders in an exercise |
| Pentest, bug bounty | Paid test; reward for reports |
| RCE | Remote code execution, the worst kind |
| Security through obscurity | Hoping that nobody finds out |

## Exercises

1. Make a threat model for a small app in which people share photos with friends. Name one threat for each letter of STRIDE.
2. "We encrypt the API key inside the app." What is wrong with that?
3. Your service needs the database. Which rights should its account have?

<details><summary>Answers</summary>

1. For example: S guess a password; T change somebody else's caption by its number; R "I never uploaded that"; I the link to a private photo can be guessed; D uploading 10 GB files; E an ordinary user calls the admin address.
2. The app has to decrypt it, so the key for that is in the app too. Anybody can take it apart. Secrets belong on the server.
3. Read and write on its own tables. No creating or deleting of tables, no access to others. For migrations, a second account.

</details>

## Going deeper

- *Security Engineering*, Ross Anderson. The best book on the entire field; older editions are free online.
- "The Protection of Information in Computer Systems", Saltzer and Schroeder.
- *Threat Modeling*, Adam Shostack.
