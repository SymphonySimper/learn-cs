# Front-end frameworks from the inside

There are many frameworks: React, Vue, Svelte, Solid, Angular. They all solve the same problem, and there are only about three solutions. If you know those, you can learn each framework in a weekend.

## The problem

Without a framework, you write *how* the page changes: "increase the number, remove the class, delete the row". With ten states that influence each other, you forget one.

The idea of all frameworks: **the view is a function of the state.**

\\[ \text{view} = f(\text{state}) \\]

You describe what it should look like for *every* state. The framework finds out what has to change. The question is only: how?

## Solution 1: compare (React)

On each change, compute the entire description anew, as light objects (**virtual DOM**), compare it with the previous one (**reconciliation**), and apply only the differences.

```js
const h = (tag, props, ...children) => ({ tag, props: props ?? {}, children });

function diff(a, b, path = "root") {
  if (a === undefined) return [`${path}: create ${b.tag ?? JSON.stringify(b)}`];
  if (b === undefined) return [`${path}: remove`];
  if (typeof a !== "object" || typeof b !== "object")
    return a === b ? [] : [`${path}: text ${JSON.stringify(b)}`];
  if (a.tag !== b.tag) return [`${path}: replace ${a.tag} by ${b.tag}`];
  const out = [];
  for (const k of new Set([...Object.keys(a.props), ...Object.keys(b.props)]))
    if (a.props[k] !== b.props[k]) out.push(`${path}: set ${k}=${b.props[k]}`);
  for (let i = 0; i < Math.max(a.children.length, b.children.length); i++)
    out.push(...diff(a.children[i], b.children[i], `${path}/${i}`));
  return out;
}

const view = ({ count, items }) =>
  h("div", null, h("p", { class: count > 1 ? "many" : "few" }, `${count} items`),
                 h("ul", null, ...items.map(i => h("li", null, i))));

console.log(diff(view({ count: 1, items: ["tea"] }), view({ count: 2, items: ["tea", "cup"] })));
console.log(diff(view({ count: 2, items: ["a", "b"] }), view({ count: 2, items: ["z", "a", "b"] })));
```

```output
[
  'root/0: set class=many',
  'root/0/0: text "2 items"',
  'root/1/1: create li'
]
[
  'root/1/0/0: text "z"',
  'root/1/1/0: text "a"',
  'root/1/2: create li'
]
```

Look at the second result. One entry was inserted at the front, and *all* rows are changed, since position is compared with position. If there are input fields inside, the text ends up in the wrong row. That is why lists need a **`key`**: a stable identity from the data. Never use the index as the key!

Trade-off: easy to understand, but it computes a lot that did not change. That is why there are `memo` and `useMemo`, which skip work, and the React compiler, which adds them for you.

## Solution 2: signals (Solid, Vue, Svelte 5, Angular)

State knows who reads it. If it changes, exactly those are updated. Nothing has to be compared.

```js
let running = null;
function signal(value) {
  const readers = new Set();
  return [
    () => { if (running) { readers.add(running); running.sources.add(readers); } return value; },
    (next) => { if (next !== value) { value = next; [...readers].forEach(r => r()); } },
  ];
}
function effect(f) {
  const run = () => {
    run.sources.forEach(s => s.delete(run)); run.sources.clear();     // dependencies anew each time
    const before = running; running = run;
    try { f(); } finally { running = before; }
  };
  run.sources = new Set(); run();
}
function computed(f) { const [get, set] = signal(); effect(() => set(f())); return get; }

const [price, setPrice] = signal(4), [count, setCount] = signal(2), [note, setNote] = signal("");
const total = computed(() => price() * count());
effect(() => console.log("total is", total()));
setCount(3);
setNote("nobody reads this, nothing runs");
setPrice(6); setCount(3);
```

```output
total is 8
total is 12
total is 18
```

25 lines, and it is the core of half a dozen frameworks. It is a graph of dependencies, like in a spreadsheet. (Real ones also collect changes, and avoid intermediate states, "glitches".)

## Solution 3: compile (Svelte, Solid, Vue Vapor)

A compiler sees at build time which part of the template depends on which state, and writes exactly the code you would have written by hand. Usually together with signals.

## Components

Pieces of view with their own state.

- **Props** down: from parent to child, read-only.
- **Events** up: the child reports, the parent decides.
- **Children / slots**: contents passed in.

State belongs in the **lowest common ancestor** of all who need it.

## State: which kind?

Most confusion comes from mixing these up:

| Kind | Example | Where |
|---|---|---|
| Server data | orders | cache library (TanStack Query, SWR) or loader |
| Address | filter, page, tab | URL |
| Local | menu open? | component |
| Form | half-typed text | the form itself |
| Global | user, theme | context, store |

Server data is not *your* state, but a *cache* of somebody else's. Treat it as one: how old may it be, when is it renewed?

And: **compute what can be computed.** `fullName` in its own state besides `first` and `last` will be wrong one day.

## Effects

An effect connects to the world *outside*: subscribe, set the title, start a timer. It has a cleanup. It is **not** for deriving state from state. "If `a` changes, set `b`" as an effect is nearly always a mistake. Compute `b` directly, or change both in the event handler.

React's rules of hooks (not in conditions, always in the same order) come from its implementation: the state is in a list and is found by *number*.

## Which one?

React has the most jobs and libraries. Svelte and Vue are quicker to learn. Solid is the fastest. For a page with little interaction: none, or **htmx** (the server sends pieces of HTML). The differences matter less than one thinks, and what you learned in this chapter applies to all.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Declarative | Describe the result |
| Virtual DOM, reconciliation | Light copy; comparison |
| Signal, fine-grained reactivity | Value that knows its readers |
| Props, state, context | From outside; own; for everybody below |
| Key | Identity in lists |
| Hook, rune, composable | Reusable logic with state (React, Svelte, Vue) |
| Controlled input | Value comes from the state |
| Lifting state up | Moving state to the common ancestor |
| Stale closure | An old function sees old values |

## Exercises

1. Add keys to `diff`: match children by `props.key`.
2. A counter shows 1 after `setCount(count + 1); setCount(count + 1)` in React. Why?
3. Extend the signals by `batch(f)`, which runs each effect at most once.

<details><summary>Answers</summary>

1. Build a map key → old child. For each new child, compare with the one of the same key; what remains is removed; then note changes of order.
2. Both use the `count` of *this* rendering, 0. `setCount(c => c + 1)` receives the current value.
3. A counter `depth` and a `Set` of pending effects. If `depth > 0`, collect instead of running, and work through the set at the end.

</details>

## Going deeper

- "Build your own React", Rodrigo Pombo, and "Building a Reactive Library from Scratch", Ryan Carniato.
- react.dev, "You Might Not Need an Effect".
- The interactive tutorials of Svelte and Solid.
