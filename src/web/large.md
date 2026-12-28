# Large front ends: state, search engines, micro-frontends and extensions

The [frameworks chapter](frameworks.md) built one component. This one is about what comes when there are 300 components and six teams: where does the state live, how do search engines find it, and how does one divide the work?

## State: first sort it

Most trouble with "state management" comes from throwing different things into one pot:

| Kind | Example | Belongs in |
|---|---|---|
| **Server state** | orders, profile | a cache with rules (TanStack Query, SWR) |
| **URL state** | page, filter, search word | the address! |
| **Form state** | half-typed input | the form |
| **Local** | menu open? | the component |
| **Global client state** | shopping basket, theme | store or context |

If you take out the first two, little is left for a global store. The test for the URL: if I send the link to somebody, should they see the same thing?

**Server state is a cache**, with all its problems ([caching](../backend/caching.md)): when is it stale, who fetches it again, what if three components want the same thing at the same time? These libraries answer that: show old immediately, fetch new in the background (**stale-while-revalidate**), one request for all, repeat on errors.

## Stores

For the rest: **Redux** and its successors have one idea. State only changes by **actions** passing through a pure function:

\\[ \text{state}' = \text{reducer}(\text{state}, \text{action}) \\]

```js
function createStore(reducer, state) {
  const listeners = new Set(), log = [];
  return {
    get: () => state, log,
    dispatch(action) { log.push(action); state = reducer(state, action); listeners.forEach(f => f(state)); },
    subscribe(select, f) {                                   // only if the selected part changes
      let old = select(state);
      const check = s => { const now = select(s); if (now !== old) { old = now; f(now); } };
      listeners.add(check);
      return () => listeners.delete(check);
    },
  };
}
const basket = (s, a) => {
  switch (a.type) {
    case "added":   return { ...s, items: { ...s.items, [a.id]: (s.items[a.id] ?? 0) + 1 } };
    case "removed": { const { [a.id]: _, ...items } = s.items; return { ...s, items }; }
    case "themed":  return { ...s, theme: a.theme };
    default: return s;
  }
};
const start = { items: {}, theme: "light" };
const store = createStore(basket, start);
store.subscribe(s => s.items, items => console.log("basket redraws:", JSON.stringify(items)));
store.dispatch({ type: "added", id: "tea" });
store.dispatch({ type: "themed", theme: "dark" });             // the basket is not redrawn
store.dispatch({ type: "added", id: "tea" });
store.dispatch({ type: "removed", id: "tea" });
console.log("one step back:", JSON.stringify(store.log.slice(0, -1).reduce(basket, start)));
```

```output
basket redraws: {"tea":1}
basket redraws: {"tea":2}
basket redraws: {}
one step back: {"items":{"tea":2},"theme":"dark"}
```

The benefit: everything that happened is a list. Debugging by turning back, undo, replaying a customer's error. It's **event sourcing** in the browser. The price is that you write a lot of code for every little thing. Smaller stores (Zustand, Jotai, signals) today often suffice.

**State machines** (XState) for processes: instead of `isLoading`, `isError`, `isOpen` with 8 combinations, one state out of four.

**Optimistic update**: show the result at once, undo it if the server refuses. For likes yes, for payments no.

## Being found: SEO without superstition

What a search engine does ([search](../databases/search.md)): **crawl** (follow links) → **render** (perhaps with JavaScript, later) → **index** → **rank**.

The technical part, which is yours:

- Put the content into the *HTML from the server*. JavaScript is executed by Google with a delay, by many others not at all (including link previews and most AI crawlers).
- Real links (`<a href>`), not `onClick`.
- Each piece of content should have one address. If there are several: `<link rel="canonical">`.
- Give each page its own `<title>` and description, one `h1`, and a sensible address.
- Right status codes: 404 for missing (not 200 with "not found"), **301** when moving. A relaunch without redirects is the classic way of losing half one's visitors.
- `sitemap.xml`; `robots.txt` controls *crawling*, not indexing (use `noindex` for that), and is no protection for secrets. Don't combine the two: if a page is blocked in `robots.txt`, the crawler never sees its `noindex`.
- **Structured data** (JSON-LD, schema.org) for prices, ratings, events.
- Speed: **Core Web Vitals** ([performance](performance.md)).
- `hreflang` for languages; **Open Graph** tags for previews.

The rest is having something worth finding. Anyone who promises "number one in two weeks" is selling something else.

## Dividing it up

**Monorepo**: apps and shared components in one repository, with a tool that builds only what's affected (Nx, Turborepo). This is a good first choice.

**Design system**: buttons, fields, dialogs once, with **design tokens** (colours, spacing as named values), documented in Storybook. Pays off from the second product.

**Micro-frontends**: each team delivers its part of the page on its own, and it's joined in the browser (module federation), at the edge or on the server. Benefit: independent deployments. Price: React three times, inconsistent look, difficult testing. It solves an *organisational* problem. If you haven't got it, you'll only have the price. Simpler and usually enough: divide by *address* (`/shop` one team, `/account` another).

## Browser extensions

Small programs with access to other people's pages. The parts:

- **Manifest**: name, rights, files.
- **Content script**: runs *in* the page, sees its DOM, but in a JavaScript world of its own.
- **Background** (service worker): no page, may use the privileged interfaces. Is stopped after about 30 seconds of inactivity, so store state.
- **Popup, options, side panel**: ordinary HTML.

They talk through messages. For the content script, the page is *hostile*: don't trust anything that comes from it.

As a user: an extension with "read and change data on all websites" sees your bank and your mails. Extensions get sold, and the new owner delivers an update. So install only a few.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Server / client state | Copy from the server; belongs to the browser |
| Store, action, reducer, selector | Place; event; pure function; excerpt |
| Prop drilling | Passing through many layers |
| Stale-while-revalidate | Old at once, new in the background |
| Optimistic UI | Show as if it had already worked |
| Crawl budget, canonical, noindex | How much is fetched; the valid address; don't list |
| Structured data, Open Graph | Machine-readable facts; preview data |
| Design tokens | Named design values |
| Micro-frontend | Separately delivered part of a page |
| Content script, manifest | Part of an extension within the page; its description |

## Exercises

1. Take an app you know. Sort five pieces of its state into the table. Is something in the wrong place?
2. Add "undo" to the store.
3. A page is empty in Google's result, although it's fine in the browser. In what order do you check?

<details><summary>Answers</summary>

2. Keep a list of past states: push before each action, pop on undo. (Immutable updates make this cheap, since the unchanged parts are shared.)
3. `curl` it: is the text in the HTML? `noindex` or `robots.txt`? Canonical to another address? Status code? Then the engine's own tool (Search Console).

</details>

## Going deeper

- "Application State Management with React", Kent C. Dodds.
- Google's "Search Essentials" (documentation): short and sober.
- "Micro Frontends", Cam Jackson (martinfowler.com), including the downsides.
