# Testing and debugging

"Testing shows the presence, not the absence of bugs" (Dijkstra). True. And yet tests are what lets you change something on Friday afternoon without fear.

## What tests are for

Not to prove that it's right. But:

1. **Changing without fear.** This is the main benefit.
2. Thinking about edge cases.
3. Showing how it's meant to be used.
4. As a hint: what's hard to test is usually badly divided.

## Kinds

- **Unit**: one function or module, in milliseconds.
- **Integration**: test several parts together, with a real database.
- **End to end**: the whole thing, through the interface. Slow, sometimes unreliable, but the closest to reality.

Many fast ones, few slow ones. And always: **test behaviour, not the inside.** If a refactoring without any change in behaviour breaks 40 tests, they're testing the wrong thing.

A good test has three steps: prepare, do, check. It has only *one* reason to fail. It gives the same result in any order, at any time of day, and without a network. And its name says what is broken when it fails.

**Mocks** replace something with a fake. Useful for what's slow, expensive or random (payments, time). Too many, and you're only testing your ideas about the others. Better: real things (a database in a container), or simple in-memory versions.

## Edge cases

Go through this list for each function:

- **How many?** None, one, two, very many.
- **Which numbers?** 0, −1, the largest possible, exactly at a limit, and one beside it.
- **What contents?** Duplicates, unsorted data, `null`, Unicode, spaces.
- **When?** Midnight, 29 February, the night the clocks change.
- **What if it's interrupted?** Two calls at the same time, or a stop in the middle.

## Property-based testing

Don't think up examples, but describe *what always holds*, and let the computer look for counter-examples:

- **There and back**: check that `decode(encode(x)) == x`.
- **Invariant**: sorted output has the same elements.
- **Oracle**: the fast version gives the same as the simple one.
- **Doesn't crash.** The weakest, and yet finds an incredible amount.

And if it finds something, it reduces the example to the smallest (**shrinking**):

```rust
/// Run-length coding, with a mistake inside: can you see it?
fn encode(s: &[u8]) -> Vec<(u8, u8)> {
    let mut out: Vec<(u8, u8)> = vec![];
    for &b in s {
        match out.last_mut() {
            Some((c, n)) if *c == b => *n = n.wrapping_add(1),
            _ => out.push((b, 1)),
        }
    }
    out
}
fn decode(r: &[(u8, u8)]) -> Vec<u8> { r.iter().flat_map(|&(b, n)| std::iter::repeat_n(b, n as usize)).collect() }

fn holds(s: &[u8]) -> bool { decode(&encode(s)) == s }

fn shrink(mut bad: Vec<u8>) -> Vec<u8> {
    let mut piece = bad.len() / 2;
    while piece > 0 {                                      // leave out pieces, as long as it still fails
        let mut i = 0;
        while i + piece <= bad.len() {
            let mut smaller = bad.clone();
            smaller.drain(i..i + piece);
            if !holds(&smaller) { bad = smaller } else { i += piece }
        }
        piece /= 2;
    }
    bad
}

fn main() {
    for s in ["", "a", "aab", "abab"] { assert!(holds(s.as_bytes())); }
    println!("hand-written examples: all pass");
    let mut seed = 5u32;
    let mut random = |n: u32| { seed ^= seed << 13; seed ^= seed >> 17; seed ^= seed << 5; seed % n };
    for attempt in 1.. {
        let mut s = vec![];
        for _ in 0..random(8) { let b = b'a' + random(3) as u8; for _ in 0..random(400) { s.push(b); } }
        if !holds(&s) {
            let small = shrink(s.clone());
            println!("attempt {attempt}: fails with {} bytes, reduced to {} times {:?}", s.len(), small.len(), small[0] as char);
            break;
        }
    }
}
```

```output
hand-written examples: all pass
attempt 3: fails with 499 bytes, reduced to 256 times 'a'
```

256 equal characters: the counter overflows. The four examples written by hand would never have found that. Libraries: `proptest`, Hypothesis, fast-check.

**Fuzzing**: millions of mutated inputs, guided by which code they reach. AFL++, `cargo fuzz`. Compulsory for everything that reads foreign data.

**Deterministic simulation** (distributed systems part), **snapshot tests**, **mutation tests** (build in mistakes: do the tests notice?).

**Coverage**: shows what is *not* tested. 100% doesn't mean that anything is checked.

**TDD**: write the test first, see it fail, make it pass, tidy up. Good for clear problems. But it is not a religion.

**Flaky tests** sometimes fail. They train everyone to ignore red. Repair them or delete them at once.

## Testing interfaces

The screen is the hardest part to test, since everything happens *later*: a click, a request, a redraw.

- **Component test**: mount one component, click, look at what's there. In milliseconds.
- **Browser automation** (Playwright, Cypress, Selenium): remote-controls a real browser, often **headless**, that is without a window.

```text
await page.goto("/login");
await page.getByLabel("Email").fill("ada@example.com");
await page.getByRole("button", { name: "Sign in" }).click();
await expect(page.getByText("Welcome, Ada")).toBeVisible();
```

- **Search as a person does**: by role and label, not by `.btn-3 > div`. This survives a redesign, and it fails if the page isn't accessible either.
- **Never `sleep(2000)`.** On a slow day the wait is too short, and on all other days it is wasted time. Wait for the *condition* instead. Good tools repeat the check by themselves until it holds or time is up (**auto-waiting**). Most unreliable (**flaky**) tests come from this.
- **Replace the network** at the edge of the browser: fixed answers, also errors and slow ones.
- **Visual comparison**: a screenshot against the approved one, pixel by pixel. Finds what no other test sees. Needs the same machine and fonts, or it raises false alarms every day.

Automate the five paths that earn money (sign up, buy, pay …), and test the rest further down.

## Contract tests

Service A calls B. A's tests use a fake B, and B's tests are green. In production it breaks, because B has renamed a field. An end-to-end test with all 30 services would find it, but nobody can keep that running.

A **contract test** divides it: A writes down what it expects ("for `GET /user/7` I need `name` as text"), and B checks *in its own CI* whether it fulfils this. Each side runs alone. A tool for this is Pact. Often a check that the API description (OpenAPI, Protobuf) has only changed compatibly is enough.

## Debugging

A bug is a place where your picture of the program and the program differ. So the work is *finding the wrong assumption*, and not "trying something out".

1. **Reproduce it** reliably, with the smallest input possible.
2. **Read the error message.** Read all of it, and begin with the *first* one.
3. **Halve.** Where is it still right, where is it already wrong? Binary search in code, in data, in the history (`git bisect`).
4. **Write a hypothesis** that you can *refute*, and an experiment for it. Change one thing at a time.
5. **Find the cause, not the symptom.** An `if x == null return` often hides it.
6. **A test** that fails without the fix.
7. Is the same mistake somewhere else as well?

If you're stuck: explain it out loud (**rubber duck**). Check the "impossible" things: is this even the code that's running? Sleep on it.

**Tools**: debugger (watch points!), `strace`, sanitizers, `rr` (record and go *backwards*), Wireshark, browser tools. And use `print` without shame.

| Behaviour | Suspect |
|---|---|
| Only sometimes | race, uninitialised memory, order of a hash map |
| Only in production | data, time zone, load, configuration |
| Disappears when you look | race, optimiser, undefined behaviour (**heisenbug**) |
| After exactly 49.7 days | 32-bit milliseconds |
| Only on the 31st | date arithmetic |

## Without tests: static checks

Types, linters, warnings as errors, sanitizers in CI. Cheaper than any test, since they look at *all* paths.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Regression | Something that worked no longer does |
| Fixture | Prepared state |
| Mock, stub, fake | Checks calls; fixed answers; simple real version |
| SUT | What is being tested |
| Flaky | Sometimes red without a reason |
| Golden / snapshot test | Compare with a stored output |
| Smoke test | Does it start at all? |
| Coverage | Share of lines executed |
| MRE / repro | Smallest example that shows the bug |
| Root cause | Actual cause |
| Headless browser | Browser without a window |
| Flaky | Sometimes red without a reason |
| Contract test | Consumer’s expectations, checked by the provider |
| Visual regression | Comparing screenshots |

## Exercises

1. Repair `encode`, and let the search run for 10,000 attempts.
2. Which properties does a function `sort` have? Find three that *together* only a right one fulfils.
3. For your next bug, keep notes: hypothesis, experiment, result. How many hypotheses were wrong?

<details><summary>Answers</summary>

1. `Some((c, n)) if *c == b && *n < 255 => *n += 1`.
2. Ascending order; same length; each value occurs as often as before. (The third already includes the second.)

</details>

## Going deeper

- *Debugging: The 9 Indispensable Rules*, David Agans. Short and entertaining.
- "How to Test", Alex Kladov (matklad).
- *Software Testing* and *Unit Testing: Principles, Practices, and Patterns*, Vladimir Khorikov.
- Julia Evans' zines and blog posts about debugging.
