# Front-end performance

Every 100 ms counts, measurably, in money. And your computer is not your users' computer: the typical phone is five to ten times slower, on a mobile network with 100 ms and more. If you test only on your own laptop, you optimise for yourself.

## What is measured

**Core Web Vitals**, from real users (**field data**), at the 75th percentile:

| | Question | Good |
|---|---|---|
| **LCP**, largest contentful paint | When is the main content there? | < 2.5 s |
| **INP**, interaction to next paint | How long after a click does something change? | < 200 ms |
| **CLS**, cumulative layout shift | How much jumps around? | < 0.1 |

In addition **TTFB** (first byte) and **FCP** (first content).

**Lab data** (Lighthouse) is for finding causes. **Field data** (RUM, or the Chrome report) decides whether there is a problem.

## LCP: load faster

In this order:

1. Make the **server fast**, and bring it near to the user: use a cache and a CDN.
2. **Main image discoverable early**: in the HTML, not from JavaScript or CSS. Give it `fetchpriority="high"`, and *not* `loading="lazy"`.
3. **Images right**: AVIF/WebP, proper size (`srcset`). Images are most of the bytes on most pages.
4. **CSS small**, scripts `defer`.
5. **Fonts**: `woff2`, only the needed characters, `font-display: swap`, preload the most important one.

Hints for the browser: `preconnect` (build the connection already), `preload` (needed on *this* page), `prefetch` (perhaps on the next one).

## INP: react faster

It is about the main thread. A click consists of: waiting until it is free + your handler + rendering.

- **Less JavaScript.** Each KB must not only be loaded but also parsed and run. 200 KB of script are much more expensive than 200 KB of image.
- **Third parties**: trackers, chat windows, ads. They are often the biggest item. Measure the page once without them.
- **Show at once, compute later**: first draw the feedback, then yield, then work.
- **Split** long tasks, or move them to a worker.
- **Virtualise** long lists. `content-visibility: auto` skips what is not visible.

## CLS: don't jump

`width` and `height` on images, reserved space for ads and later content, fallback fonts with similar measurements (`size-adjust`), nothing inserted *above* what is being read.

## 60 pictures per second

You have 16.7 ms per frame, and the browser needs some of that, so about 10 ms are left for you. Animate only `transform` and `opacity`, because they need no new layout. Avoid layout thrashing. Use `will-change` rarely, because every layer costs memory.

## Measuring

The *Performance* tab: record, act, look. Long tasks have a red corner. The **flame chart** shows from top to bottom who called whom; width is time. Also switch on **CPU 4× slowdown** and *Slow 4G*, to feel what your users feel.

You can also measure in code:

```js
const slowSum = n => { let s = 0; for (let i = 0; i < n; i++) s += Math.sqrt(i); return s; };
performance.mark("begin");
slowSum(3e6);
const m = performance.measure("sum", "begin");
console.log(m.name, m.duration > 0);

// How long would the main thread be blocked? Work in slices of 8 ms, and yield in between.
async function sliced(items, work, budget = 8) {
  let start = performance.now(), slices = 1, longest = 0;
  for (const item of items) {
    work(item);
    const used = performance.now() - start;
    longest = Math.max(longest, used);
    if (used > budget) { await new Promise(r => setTimeout(r)); slices++; start = performance.now(); }
  }
  return { slices, longest };
}
const r = await sliced(Array(200).fill(50_000), slowSum);
console.log(r.slices > 1 || r.longest < 8, r.longest < 50);
```

```output
sum true
true true
```

## Memory

A page that stays open all day must not grow. The usual leaks: listeners on `window`, timers, observers that were never removed; caches without a limit; removed DOM nodes to which something still refers. Take two *heap snapshots* in the *Memory* tab, and compare.

## Perceived speed

- Under 100 ms feels immediate. Under 1 s, the thought is not interrupted. After 10 s, the user is gone.
- **Skeletons** seem faster than a spinner. A spinner that flashes for 50 ms seems slower than none.
- **Optimistic updates**: show the result right away and take it back on an error.
- **Preload** when hovering: 200 ms gained as a gift.

## Budget

"No more than 150 KB of JavaScript on the start page", checked in CI. Without a limit, each page grows, a little with each feature, and nobody is to blame.

## Jargon you can now read

| Term | Meaning |
|---|---|
| LCP, INP, CLS | Loading, reacting, jumping |
| TTFB, FCP | First byte, first content |
| RUM / lab data | Real users / test environment |
| Critical CSS | What is needed for the visible part |
| Main thread blocking, TBT | Blocked time |
| Jank | Stutter through missed frames |
| Resource hints | `preload`, `preconnect`, `prefetch` |
| Flame chart | Picture of the calls over time |
| Virtualisation, windowing | Only the visible part in the DOM |

## Exercises

1. Measure a page you know with Lighthouse (mobile). What is the LCP element, and why does it come late?
2. A shop has an LCP of 4 s. The main image is set by JavaScript as a CSS background. Explain and improve it.
3. A filter field stutters with 5000 entries. Three solutions?

<details><summary>Answers</summary>

2. The browser learns of the image only after loading and running the script. `<img fetchpriority="high">` in the HTML.
3. Virtualise the list. Treat the list as less urgent than the field (`startTransition`, debounce). Filter in a worker, or on the server.

</details>

## Going deeper

- web.dev/learn/performance.
- *High Performance Browser Networking*, Ilya Grigorik.
- "The Performance Inequality Gap", Alex Russell: which device to test on.
