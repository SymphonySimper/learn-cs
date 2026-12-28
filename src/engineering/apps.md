# Mobile, desktop and command-line apps

The web isn't everything. This chapter shows how programs that run on users' own devices are built: phones, computers, terminals. The ideas of the web part return under other names.

## Common to all: the event loop

A program with an interface waits for events, reacts, draws. *One* thread (**main** or **UI thread**) may touch the interface. If you do heavy work on it, everything freezes ("not responding"). So: work in the background, and pass the result back to the main thread.

And the interface is a **function of the state**, declarative: SwiftUI, Jetpack Compose, Flutter, React Native are all children of the same idea.

## Phones

What's different from a computer:

- **You can be killed at any time.** The system needs memory, and your app is in the background. So save the state constantly, and restore it as if nothing had happened. (**Lifecycle**: active → background → suspended → dead.)
- **Battery.** Radio is expensive: collect requests. Don't wake up in the background without need.
- **The network comes and goes.** Tunnel, lift. **Offline first**: work locally, synchronise later (→ CRDTs).
- **Permissions**: ask at the moment when the reason is obvious.
- **Old versions live for ever.** Users don't update. Your server must understand clients that are two years old. Build in "please update" *from the beginning*.
- **Shops**: review takes days. Feature flags, gradual roll-out. 15–30% commission.
- **Fingers**: targets of at least 44 points. Notches, dark mode, font sizes.

**Which way should you choose?**

| | | |
|---|---|---|
| **Native** | Swift/SwiftUI, Kotlin/Compose | best feeling, everything twice |
| **React Native** | JS, native elements | web knowledge usable |
| **Flutter** | Dart, draws everything itself | the same everywhere |
| **Kotlin Multiplatform** | shared logic, native interface | middle way |
| **PWA** | website that can be installed | no shop, fewer possibilities |

First ask whether a good website is enough.

**Push**: runs through Apple's or Google's servers (APNs, FCM), since only *one* connection stays open for all apps. Delivery isn't guaranteed.

The inside of all this is in [building mobile apps](mobile.md).

## Desktop

- **Native**: Win32/WinUI, AppKit/SwiftUI, GTK/Qt. The app fits in with the system, but you write it separately for each one.
- **Electron**: brings along a whole browser. 150 MB, but one code base and web developers. VS Code shows that it can be good.
- **Tauri**: uses the system's browser, with Rust in the background. The app is only a few MB large.
- **Immediate mode** (Dear ImGui, egui): "draw a button *now*, was it clicked?" in every frame. The interface keeps no state of its own. Ideal for tools and games.

What gets forgotten: signing and **notarising** (otherwise there's a warning at start), automatic updates, several screens with different density, keyboard shortcuts of each system, sleep mode, accessibility.

## Command line

The oldest, and for tools still the best interface: it can be combined, automated, used over SSH.

Good manners:

- `--help` with *examples*. `--version`.
- **Results to `stdout`, everything else to `stderr`.** Otherwise `|` breaks.
- **Exit code** 0 means success, and any other number means an error.
- Read from `stdin` if there's no file (`-`).
- `--json` for machines. Colours only if the output is a terminal, and respect `NO_COLOR`.
- Ask before destroying; `--yes` for scripts; `--dry-run`.
- Errors say *what to do*: "No config found. Create one with `app init`."
- Settings are looked up in this order: flag > environment variable > file > default.
- Respond within 100 ms, progress display after 1 s.

```rust
use std::io::{self, BufRead, IsTerminal, Write};

struct Options { ignore_case: bool, count: bool, pattern: String }

fn parse(args: &[&str]) -> Result<Options, String> {
    let (mut o, mut rest) = (Options { ignore_case: false, count: false, pattern: String::new() }, vec![]);
    for a in args {
        match *a {
            "-i" | "--ignore-case" => o.ignore_case = true,
            "-c" | "--count" => o.count = true,
            f if f.starts_with('-') && f.len() > 1 => return Err(format!("unknown option {f}")),
            word => rest.push(word),
        }
    }
    match rest[..] { [p] => { o.pattern = p.into(); Ok(o) } _ => Err("expected exactly one PATTERN".into()) }
}

fn run(args: &[&str], input: impl BufRead, out: &mut impl Write, colour: bool) -> Result<bool, String> {
    let o = parse(args)?;
    let fold = |s: &str| if o.ignore_case { s.to_lowercase() } else { s.to_string() };
    let (needle, mut found) = (fold(&o.pattern), 0);
    for line in input.lines() {
        let line = line.map_err(|e| format!("cannot read: {e}"))?;
        if !fold(&line).contains(&needle) { continue; }
        found += 1;
        let text = if colour { line.replace(&o.pattern, &format!("\x1b[31m{}\x1b[0m", o.pattern)) } else { line };
        if !o.count && writeln!(out, "{text}").is_err() { return Ok(true); }        // `| head` has closed: stop quietly
    }
    if o.count { let _ = writeln!(out, "{found}"); }
    Ok(found > 0)
}

fn main() {
    // A real tool uses std::env::args(), io::stdin().lock() and std::process::exit(code); here, fixed values.
    let text = "Error: disk full\nall fine\nerror: no network\n";
    for args in [&["error"][..], &["-i", "-c", "error"], &["nothing"], &["--colour", "x"]] {
        let colour = io::stdout().is_terminal() && std::env::var_os("NO_COLOR").is_none();
        let code = match run(args, text.as_bytes(), &mut io::stdout(), colour) {
            Ok(true) => 0,
            Ok(false) => 1,                                     // like grep: nothing found
            Err(e) => { println!("(stderr) find: {e}\n(stderr) usage: find [-i] [-c] PATTERN"); 2 }
        };
        println!("{args:?} -> exit code {code}");
    }
}
```

```output
error: no network
["error"] -> exit code 0
2
["-i", "-c", "error"] -> exit code 0
["nothing"] -> exit code 1
(stderr) find: unknown option --colour
(stderr) usage: find [-i] [-c] PATTERN
["--colour", "x"] -> exit code 2
```

In practice, `clap` (Rust) reads arguments, including help and shell completion. **TUI** (text interfaces such as `htop`): `ratatui`. The terminal is controlled by **escape sequences**: `\x1b[31m` = red, `\x1b[2J` = clear.

## Local data

**SQLite** is right for nearly everything. It has transactions, survives a crash, and is a single file. For small settings, use JSON or TOML: write to a temporary file, `fsync`, rename.

Put files in the right place: `~/.config`, `~/.cache`, `~/.local/share` (XDG), `%APPDATA%`, `~/Library`. Version the schema, since users will skip five versions.

## Extending

Plugins make programs live long (editors, browsers). Ways: scripts (Lua), separate process with a protocol (LSP), **Wasm** (sandboxed, any language). A plugin interface is a promise for years.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Main thread, ANR, jank | UI thread; "not responding"; stuttering |
| Lifecycle | States of an app |
| Deep link | Address that leads into an app |
| Sideloading | Installing without a shop |
| SDK, API level | Building kit; version of the system interface |
| Code signing, notarisation | Signature; checked by Apple |
| TTY, ANSI escape | Terminal; control characters |
| Immediate / retained mode | Draws anew each time / keeps a tree |
| Telemetry | Reported usage data (ask first!) |

## Exercises

1. Turn the program into a real tool with `std::env::args` and `stdin`. Test `| head -1`.
2. Why should an app not save "when closing"?
3. Build a small app for yourself: one list, offline, SQLite. In a kind you've never used.

<details><summary>Answers</summary>

2. The system may kill it without warning. Save after each change.

</details>

## Going deeper

- "Command Line Interface Guidelines" (clig.dev).
- Apple's Human Interface Guidelines; Material Design.
- "Local-first software", Ink & Switch.
