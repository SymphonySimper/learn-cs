# Reverse engineering and forensics

Everyone else in this book goes from an idea to a program. Here it goes backwards: you have a finished program without source code, a file in an unknown format, or a computer that has been broken into. What happened here? What does it do?

You already have the tools: assembly, file systems, memory, protocols. This chapter puts them to work.

**What's allowed**: your own programs, those you have permission for, and exercises (**CTF**, crackmes). In many countries, reverse engineering for compatibility or security research is protected, but not in every case, and licence terms may say otherwise. Run malware only in an isolated virtual machine without a network.

## An unknown file

First from the outside, without running anything (**static analysis**):

```bash
file mystery.bin; xxd mystery.bin | head; strings -n 8 mystery.bin | less
```

- **Magic bytes** at the beginning: `7f 45 4c 46` = ELF, `MZ` = Windows, `PK` = ZIP (also `.docx`, `.jar`, `.apk`), `89 50 4e 47` = PNG.
- **Strings**: error messages, URLs, paths, forgotten names. Astonishingly often this answers the question.
- **Entropy**: how random do the bytes look? Text 4–5 bits per byte, machine code about 6, compressed or encrypted nearly 8.

```python
import math, zlib, random
from collections import Counter
random.seed(1)

def entropy(b): return sum(n / len(b) * math.log2(len(b) / n) for n in Counter(b).values())

text = " ".join(random.choice("the cat sat on a mat and saw the dog run to the bird".split()) for _ in range(900)).encode()
key = 0x5A
image = (b"\x7fELF" + bytes(700) + bytes(b ^ key for b in b"http://update.evil.example/get?id=" * 8) + bytes(200)
         + text + zlib.compress(text * 4) + random.randbytes(1500))

for start in range(0, len(image), 512):
    e = entropy(image[start:start + 512])
    kind = "empty" if e < 1 else "text or data" if e < 6 else "compressed or encrypted"
    print(f"{start:>5} {'#' * round(e * 4):<32} {e:.1f} {kind}")

print("plain search for 'http':", image.find(b"http"))
for k in range(1, 256):                                                     # the laziest encryption there is
    i = image.find(bytes(b ^ k for b in b"http"))
    if i >= 0: print(f"with XOR {k:#x}, at {i}:", bytes(b ^ k for b in image[i:i + 34]).decode())
```

```output
    0                                  0.1 empty
  512 ############                     3.1 text or data
 1024 #############                    3.4 text or data
 1536 ##############                   3.5 text or data
 2048 ##############                   3.5 text or data
 2560 ##############                   3.5 text or data
 3072 ##############                   3.5 text or data
 3584 ##############                   3.5 text or data
 4096 ###############                  3.9 text or data
 4608 ##############################   7.5 compressed or encrypted
 5120 ##############################   7.4 compressed or encrypted
 5632 ##############################   7.6 compressed or encrypted
 6144 ##############################   7.6 compressed or encrypted
 6656 ##############################   7.4 compressed or encrypted
plain search for 'http': -1
with XOR 0x5a, at 704: http://update.evil.example/get?id=
```

XOR with one byte is really used by malware to hide from `strings`. With 255 attempts it's open.

## An unknown format

Compare two files that differ in *one* known thing. Look for: a signature, lengths (does a number match the size of the rest?), counters, offsets that point to something, checksums at the end. Remember that numbers are often little-endian! Then write down your understanding as code: **ImHex** and **Kaitai Struct** turn a description into a parser.

## An unknown program

A **disassembler** gives assembly, and a **decompiler** (Ghidra, free, from the NSA; IDA; Binary Ninja) something similar to C:

```text
undefined4 FUN_00401196(char *param_1) {
  int iVar1 = strcmp(param_1, "s3cret");
  if (iVar1 == 0) { ... }
```

Names, types and comments are gone. The work consists of giving them back: rename `FUN_00401196` to `check_password`, and the callers become clearer at once. Begin with what you *know*, imported functions and strings, and work your way from there. As in a [large codebase](../engineering/codebases.md), only without names.

Learn to see patterns: loops, `switch` tables, structures (`[rax+0x18]` everywhere = a field), C++ virtual calls (`call [rax+0x10]`), constants. `0x67452301` is MD5 or SHA-1, `0x9E3779B9` is a hash or TEA. Search engines know nearly every constant.

**Bytecode** (Java, .NET, Python) keeps names, so it decompiles almost perfectly. **Minified JavaScript** is laborious, but there.

## Watching it run

**Dynamic analysis**: breakpoints, `strace` (which files, which connections?), Wireshark, and **Frida**, which hooks functions in the running program and shows arguments and results.

Malware defends itself: **packers** (the real code is only unpacked in memory; then take it from there), detecting debuggers and virtual machines, waiting for days.

**Diffing patches**: compare the program before and after a security update. What changed is where the hole was. That's why updates are urgent *from the day they appear*.

## Forensics: what happened here?

The first rule: **don't destroy evidence.** Not even by looking at it.

1. **From fleeting to lasting**: memory, network connections and running processes *first*, then the disk. Pulling the plug deletes the most interesting things.
2. **Copy**: bit by bit, write-protected, and note the hash. Work only on the copy.
3. **Write down** who did what and when (**chain of custody**).
4. **Timeline**: join all sources by time.

People often overlook these:

- **Deleted isn't gone.** Only the entry disappears, and the blocks remain until they're overwritten. **Carving** searches the raw disk for magic bytes. (With SSDs it's different: after TRIM, deleted blocks can usually no longer be read, and the controller erases them at some later time. So they are usually lost, but there is no guarantee.)
- Traces: browser history, `~/.bash_history`, Windows Prefetch and registry, thumbnails of deleted pictures, logs on *other* machines.
- **Metadata**: photos contain place and camera, and documents their authors.
- **Memory images** (Volatility): processes, keys, commands that never touched the disk.
- Attackers falsify time stamps. If one source contradicts the others, that's the interesting one.

**Indicators of compromise** (IoC): hashes, addresses, domains that others can look for. **YARA** rules describe patterns in files, **Sigma** those in logs. **MITRE ATT&CK** is a catalogue of what attackers do, from the first access to exfiltration.

**Steganography** hides *that* there is a message, e.g. in the lowest bit of the pixels. A statistical test often finds it, since those bits then look *too* random.

## What it's good for

Analysing malware, finding holes, keeping old hardware alive (drivers without documentation), opening your own old files, checking whether an app does what it says, and understanding what the compiler made of your code (→ godbolt.org). Anyone who has read a decompiled program of their own never again trusts "nobody will see that in the binary".

## Jargon you can now read

| Term | Meaning |
|---|---|
| RE, reversing | Reverse engineering |
| Static / dynamic analysis | Without / with running it |
| Disassembler, decompiler | To assembly; to something like C |
| Stripped | Names have been removed |
| Packer, obfuscation | Hidden until it runs; made confusing |
| Hooking | Getting in between a call |
| CTF, crackme | Competition; exercise for cracking |
| Artefact, IoC | Trace; sign of a break-in |
| Carving | Finding files without a directory |
| DFIR | Digital forensics and incident response |
| Chain of custody | Complete record of who had the evidence |
| YARA | Rules for recognising files |

## Exercises

1. Compile a C program that asks for a password. Find the password with `strings`. Hide it with XOR, and find it again.
2. Open the program in Ghidra, and rename everything until `main` is readable.
3. Open a `.docx` with `unzip`. What does it reveal that isn't in the text?
4. A server has been broken into, and is still running. A colleague wants to restart it. What do you say?

<details><summary>Answers</summary>

4. Separate it from the network, but leave it on: memory, processes and connections would be lost. First take a memory image, then the disk, then rebuild from scratch (not repair).

</details>

## Going deeper

- *Practical Malware Analysis*, Sikorski and Honig.
- *Reverse Engineering for Beginners*, Dennis Yurichev. Free online.
- pwn.college and crackmes.one for practice.
- *The Cuckoo's Egg*, Cliff Stoll: a 75-cent accounting error leads to a spy. True, from 1989, and reads like a thriller.
