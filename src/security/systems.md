# System security and malware

Somewhere, someday, an attacker gets in. This chapter is about the layer that then decides whether it becomes an incident or a catastrophe: isolation, rights, detection and recovery.

## Rights in the operating system

**DAC** (discretionary access control) is the usual model: the owner decides (`chmod`). Its weakness: every program you start has *all* your rights. A game can read your SSH keys.

**MAC** (mandatory access control): the system sets rules that even the owner cannot override. SELinux and AppArmor say "the web server may read these folders and nothing else", even if it runs as root.

**Capabilities** (as an idea): a right is an object that you hold and can pass on, such as an open file descriptor. A program can only do what it was handed. No confused deputy.

## Sandboxes

Take away rights from a program *before* it touches untrusted data. On Linux, there are these tools:

- **seccomp**: only certain system calls allowed.
- **Namespaces**: own view of processes, network, files (containers).
- **Landlock**: a process restricts its own file access.
- **Separate user** without rights.

**Privilege separation** means to split the program. OpenSSH has a small part with rights and a large one without them that talks to the network. The browser runs each site in its own process, which is not allowed to open any file but must ask the main process.

How strong is the wall? From weak to strong: process < container < gVisor < virtual machine < separate computer. Containers share the kernel, so a hole in the kernel breaks through all of them. For foreign code, use a (micro) VM.

## From power button to login

What if the attacker changes the operating system itself? The answer is a **chain of trust** from the hardware up:

1. **Secure Boot**: the firmware starts only signed boot loaders, these only signed kernels.
2. **Measured boot**: the **TPM** chip records hashes of everything that was started.
3. **Disk encryption** (LUKS, BitLocker, FileVault): the TPM releases the key only if the measurements are right.

Disk encryption protects a computer that is *switched off* against theft. While it runs, the key is in memory.

## Malicious software

| Kind | What it does |
|---|---|
| Virus | attaches itself to files and spreads with them |
| Worm | spreads by itself over the network |
| Trojan | pretends to be something useful |
| Ransomware | encrypts, and often also copies, then demands money |
| Rootkit | hides itself, up to within the kernel |
| Botnet | many infected devices under one command: spam, DDoS |
| Infostealer | grabs passwords, cookies, wallets, and vanishes |

Detection works by **signature** (known patterns; easily circumvented by changing the file) and by **behaviour** ("a word processor starts a shell, which downloads something").

The theory part gives a limit: whether a program is malicious cannot be decided in general (Rice's theorem). Every scanner makes mistakes in one direction or the other.

## Ransomware

The most frequent serious incident. What decides the outcome:

- **Backups by the 3-2-1 rule**: 3 copies, 2 kinds of media, 1 elsewhere. One of them should be **unchangeable**, or offline. Attackers delete backups first.
- **Restoring must be rehearsed.** A backup that has never been restored is a hope.
- Require MFA on every remote access.
- Updates for everything that can be reached from the internet, within days.

## Seeing it

You can't defend what you don't see.

- **Logs** collected centrally, where a compromised machine cannot delete them.
- Which events? Logins, changes of rights, new administrators, unusual amounts of data leaving.
- **Honeytokens**: a false password in a file, or an account that nobody uses. If it is used, someone is there. Cheap, and almost without false alarms.
- **Alert fatigue**: a thousand alarms a day are the same as none.

```python
from collections import defaultdict, deque

def watch(events, limit=3, window=60):
    recent = defaultdict(deque)                       # failures per address
    for time, address, user, ok in events:
        q = recent[address]
        while q and q[0] <= time - window: q.popleft()
        if ok:
            if len(q) >= limit: yield f"t={time}: {address} got in as {user} after {len(q)} failures"
        else:
            q.append(time)
            if len(q) == limit: yield f"t={time}: {address} is guessing"

events = [(1, "10.0.0.9", "ada", False), (5, "203.0.113.7", "root", False),
          (6, "203.0.113.7", "admin", False), (7, "10.0.0.9", "ada", True),
          (8, "203.0.113.7", "test", False), (30, "203.0.113.7", "test", True)]
for alert in watch(events): print(alert)
```

```output
t=8: 203.0.113.7 is guessing
t=30: 203.0.113.7 got in as test after 3 failures
```

Ada mistyped once: no alarm. The other address deserves a call at night.

## When it happens

1. **Preparation**: who decides, who is called, where is the plan (on paper too).
2. **Detect** the attack, and judge how bad it is.
3. **Contain**: isolate from the network, but do not switch off, since traces are in memory.
4. **Eradicate**: close the entrance, change *all* keys, set up machines anew instead of "cleaning" them.
5. **Recover** from clean backups, watch closely.
6. **Learn** from it: write a report without blame.

Be aware of duties to report. In the EU, 72 hours after becoming aware for personal data.

## For yourself

A password manager, passkeys or MFA for mail first (all else can be reset through it), automatic updates, disk encryption, backups. That is 95% of what you can do privately.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Sandbox, sandbox escape | Restricted environment; breaking out |
| Privilege separation | Small part with rights, large part without |
| Hardening | Switching off what is not needed |
| Root of trust | What you have to believe at the start, usually a chip |
| TEE, confidential computing | Area that even the operating system cannot see into |
| IOC | Indicator of compromise: a trace of an attack |
| EDR, SIEM, SOC | Watching end devices; collecting events; the people who watch |
| C2 | Command and control: the attacker's server |
| Exfiltration | Taking data out |
| Air gap | Not connected to any network |

## Exercises

1. Your web server converts uploaded images with a C library. How do you limit the damage of a hole in it?
2. Why is "all containers of all customers on one host" riskier than one VM each?
3. Your backups run each night to a network drive that all servers may write to. What is wrong?

<details><summary>Answers</summary>

1. A separate process without network, with read access to one file and write access to one, seccomp, limits on time and memory. Better still: a memory-safe library, or WebAssembly.
2. A single hole in the shared kernel is enough. In the VM, one in the much smaller hypervisor interface is needed.
3. An attacker on any server can encrypt the backups too. The backup system should *fetch* the data, and older states must be unchangeable.

</details>

## Going deeper

- *Security Engineering*, Ross Anderson.
- *Practical Malware Analysis*, Sikorski and Honig.
- "Reflections on Trusting Trust", Ken Thompson: three pages on a compiler with a back door that is in no source code. Read it.
