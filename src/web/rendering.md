# Rendering strategies: SSR, SPA and the rest

Where does HTML arise: beforehand, on the server, or in the browser? It is a question of trade-offs with an alphabet soup of names. This chapter sorts them by two questions: **when** is the HTML made, and **where**?

## Four pure forms

**SSG**, static site generation: the pages are made once, when building. They are files on a CDN, which is as fast and robust as possible. Use it for everything that is the same for everyone and changes rarely: this book, documentation, blogs.

**SSR**, server-side rendering: the page is made at each request. So it is always current, and can be personal. But the server has work each time.

**CSR / SPA**, client-side rendering, single-page application: the server sends an empty page and a program. This fetches data and builds everything. Feels like an app afterwards, but the beginning is slow: HTML → JS → run → data → *then* something to see. For applications behind a login: drawing programs, mail.

**MPA**, multi-page application: this is the classic way, where every click loads a page. With fast servers and view transitions, it is better today than its reputation.

```js
// Time until the main content can be seen, in ms.
const net = { rtt: 100, js: 800, run: 300, server: 80, query: 40 };
const plans = {
  "static on a CDN": n => 2 * 20 + 20,                                 // a server near the user
  "server-rendered": n => 2 * n.rtt + n.rtt + n.server + n.query,      // connect, then one request
  "client-rendered": n => 3 * n.rtt + n.js + n.run + n.rtt + n.query,  // HTML, script, run, data
};
for (const [name, plan] of Object.entries(plans)) console.log(name.padEnd(16), plan(net));
```

```output
static on a CDN  60
server-rendered  420
client-rendered  1540
```

The numbers are assumptions for a moderate phone. The relationship is what counts.

## Hydration

The usual compromise: the server sends finished HTML, so you see something at once. Then the program loads and "brings it to life": builds its inner state and attaches the listeners. This is called **hydration**.

Problems:

- **Everything twice**: first the HTML, then the same data and components again as JavaScript.
- **Uncanny valley**: it looks ready and does not react.
- **Hydration mismatch**: server and browser compute something different (time, time zone, random). `typeof window` in rendering is a typical culprit.

## Doing less

- **Islands** (Astro): the page is static HTML. Only single areas (the shopping cart) are alive.
- **Streaming SSR**: send the frame immediately, slow parts later, through the same connection.
- **Server components** (React): components that run *only* on the server. Their code never reaches the browser, and they may ask the database directly. The boundary (`"use client"`) needs getting used to.
- **Resumability** (Qwik): put the state into the HTML, load code only on the first click.
- **htmx, Hotwire, LiveView**: the server sends pieces of HTML, or a connection remains open and it sends differences.

## Mixtures

- **ISR**, incremental static regeneration: static, but renewed after x seconds. That is stale-while-revalidate for pages.
- **Edge rendering**: on servers near the user. Useful only if the *data* are near as well. Otherwise each query crosses the ocean.

The large frameworks (Next.js, Nuxt, SvelteKit, Astro) let you choose for each *page*.

## Waterfalls

The most frequent speed problem: a component loads, then renders its child, which then loads …

```text
layout  |----|
  page       |----|
    list          |----|         three round trips in succession
```

Load at the top, for the *route*, everything in parallel. Better still, begin on the server, which has 1 ms to the database and not 100.

## Decision

| You are building | Take |
|---|---|
| Blog, docs, marketing | static |
| Shop, news, forum | server-rendered + islands, or light hydration |
| Tool behind a login | SPA, or SSR with hydration |
| Internal form application | server-rendered + htmx |
| Drawing program, game | SPA |

The question "does it work if the JavaScript has not loaded *yet*?" is more useful than "without JavaScript?". Because that is everyone's state in the first seconds.

## Search engines

Google runs JavaScript, but later and not always completely. Many others (and previews in chats) don't. What is to be found should be in the HTML.

## Build tools

**Bundler** (Vite, Rolldown, esbuild, Webpack): follow the imports, put many files into few, remove what is unused (**tree shaking**), shorten names (**minify**), split by page (**code splitting**), put hashes in the names. **Transpile** means to turn new syntax into old. **Source maps** lead from the result back to your code. **HMR** swaps modules during development without a reload.

## Jargon you can now read

| Term | Meaning |
|---|---|
| SSG, SSR, CSR, ISR | When and where the HTML is made |
| SPA, MPA | One page that rebuilds itself; many |
| Hydration | Bringing server HTML to life |
| Island | Living area in static HTML |
| RSC | React Server Components |
| Waterfall | Loading in succession |
| Tree shaking, code splitting | Leaving out unused code; dividing |
| Edge | Near the user |
| Meta-framework | Next, Nuxt, SvelteKit … |

## Exercises

1. Which strategy: (a) a timetable, (b) a chat, (c) the pages of a million products?
2. A page shows "3 minutes ago" and reports a hydration mismatch. Solution?
3. Why is an SPA with a login page and 20 areas fast after all with code splitting?

<details><summary>Answers</summary>

1. (a) Server, cached briefly. (b) SPA. (c) Static on first request, then cached (ISR), with prices loaded live.
2. Send the exact time in the HTML, and compute the relative one only in the browser after hydration.
3. The login page only loads its own code. The rest comes when needed, preloaded when the mouse hovers over the link.

</details>

## Going deeper

- patterns.dev: rendering patterns with pictures.
- "The Cost of JavaScript", Addy Osmani.
- "Islands Architecture", Jason Miller.
