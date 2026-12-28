# Async and the event loop

JavaScript has *one* thread. Nevertheless a page loads data, runs animations and reacts to clicks, all at the same time. How? With the **event loop**, which you already know from sockets.

## The model

```text
loop for ever:
    take ONE task (click, timer, network answer)     run it to the end
    empty the ENTIRE microtask queue                 (promises)
    if it is time for a frame: requestAnimationFrame, style, layout, paint
```

**Run to completion**: a task is never interrupted. So inside a function there are no data races. But also: as long as it runs, *everything* stands still.

```js
console.log("1 script");
setTimeout(() => console.log("5 timer"), 0);
Promise.resolve().then(() => console.log("3 microtask"))
                 .then(() => console.log("4 another microtask"));
console.log("2 end of script");
```

```output
1 script
2 end of script
3 microtask
4 another microtask
5 timer
```

Microtasks come before timers, and before painting. An endless chain of microtasks therefore freezes the page. An endless chain of `setTimeout` doesn't.

## Promises

A **promise** stands for a value that will come later. Three states: *pending*, *fulfilled*, *rejected*. The change happens once.

`await` pauses the *function*, not the thread. Beneath it is a state machine, as with `async` in Rust. The difference: a JavaScript promise starts running immediately.

```js
const sleep = (ms, value) => new Promise(done => setTimeout(done, ms, value));
const time = async (name, f) => {
  const t = performance.now(), r = await f();
  console.log(name, r, `~${Math.round((performance.now() - t) / 50) * 50} ms`);
};
await time("one after the other", async () => [await sleep(100, "a"), await sleep(100, "b")]);
await time("together           ", () => Promise.all([sleep(100, "a"), sleep(100, "b")]));
await time("the first          ", () => Promise.race([sleep(200, "slow"), sleep(50, "fast")]));

const fail = () => Promise.reject(new Error("no network"));
const results = await Promise.allSettled([sleep(10, "ok"), fail()]);
console.log(results.map(r => r.value ?? r.reason.message));
```

```output
one after the other [ 'a', 'b' ] ~200 ms
together            [ 'a', 'b' ] ~100 ms
the first           fast ~50 ms
[ 'ok', 'no network' ]
```

`await` in a loop is the most frequent brake: ten requests one after another. If they are independent: `Promise.all`. If there are a thousand: with a limit.

```js
async function pool(items, limit, work) {
  const results = [], queue = items.entries();                 // shared by all workers
  let active = 0, peak = 0;
  await Promise.all(Array.from({ length: limit }, async () => {
    for (const [i, item] of queue) {
      peak = Math.max(peak, ++active);
      results[i] = await work(item);
      active--;
    }
  }));
  return { results, peak };
}
console.log(await pool([1, 2, 3, 4, 5, 6, 7], 3, async n => { await new Promise(r => setTimeout(r, 10)); return n * n; }));
```

```output
{
  results: [
     1,  4,  9, 16,
    25, 36, 49
  ],
  peak: 3
}
```

## Mistakes

**Forgotten `await`**: you hold a promise instead of the value, and an error disappears. The linter rule `no-floating-promises` finds it.

**`forEach` with `async`** does not wait. Use `for ... of` or `Promise.all(list.map(...))` instead.

**Races** do exist, namely *between* two `await`s. The user types "a", then "ab". The answer for "a" comes *after* the one for "ab" and overwrites it:

```js
const answerTime = { a: 60, ab: 20 };
const fetchResults = (q, signal) => new Promise((ok, no) => {
  const t = setTimeout(ok, answerTime[q], `results for ${q}`);
  signal?.addEventListener("abort", () => { clearTimeout(t); no(signal.reason); });
});

let shown;
async function naive(q) { shown = await fetchResults(q); }
await Promise.all([naive("a"), naive("ab")]);
console.log("naive shows:", shown);

let current;
async function careful(q) {
  current?.abort();                                       // the old one no longer matters
  const mine = current = new AbortController();
  try { shown = await fetchResults(q, mine.signal); }
  catch (e) { if (e.name !== "AbortError") throw e; }
}
await Promise.all([careful("a"), careful("ab")]);
console.log("careful shows:", shown);
```

```output
naive shows: results for a
careful shows: results for ab
```

`fetch` accepts the same `signal`. `AbortSignal.timeout(5000)` gives a time limit; `fetch` has none by itself. And `fetch` does *not* reject on a 404 or 500: check `response.ok`.

## Long work

More than 50 ms on the main thread counts as a **long task**. What to do:

1. Do less.
2. **Split up** the work, and let the browser do other things in between: `await scheduler.yield()`, or `setTimeout`.
3. A **web worker**: a real second thread, without DOM and without shared memory. Data are copied, or handed over (*transferable*).

`requestAnimationFrame(f)`: call before the next frame. For animations, instead of `setTimeout`. `requestIdleCallback`: if there is nothing else to do.

## Streams

Do not wait for the whole, but process what arrives:

```js,no_run
const response = await fetch("/log");
for await (const chunk of response.body.pipeThrough(new TextDecoderStream())) show(chunk);
```

## In Node

The same model, with **libuv** beneath it. Network with `epoll`; files and some cryptography in a pool of 4 threads. A synchronous call (`readFileSync`) or a slow regex in a server blocks *all* users.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Event loop | Takes one task after the other |
| Task / microtask | Timer, click / promise continuation |
| Call stack | Functions running at present |
| Callback hell | Nesting before there were promises |
| Unhandled rejection | Error in a promise that nobody catches |
| AbortController | Cancels |
| Long task | Over 50 ms on the main thread |
| Web worker | Second thread without DOM |

## Exercises

1. Order: `setTimeout(A,0); Promise.resolve().then(B); (async()=>{C; await null; D})(); E`
2. Write `retry(f, times)` with exponential backoff.
3. A page shows "Loading …" before a computation of 2 s: `el.textContent = "Loading"; compute();`. You never see it. Why?

<details><summary>Answers</summary>

1. C, E, B, D, A.
2. `for (let i = 0; ; i++) try { return await f(); } catch (e) { if (i >= times) throw e; await sleep(2 ** i * 100 * Math.random()); }`
3. Painting comes only after the task. Yield before computing, or better, compute in a worker.

</details>

## Going deeper

- "What the heck is the event loop anyway?", Philip Roberts, and "In The Loop", Jake Archibald (talks).
- MDN, "Using promises".
