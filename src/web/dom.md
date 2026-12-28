# The DOM and browser APIs

The DOM is the page as a tree of objects. If you change the tree, you change the page. All frameworks do in the end only what this chapter shows.

## Finding, creating, changing

```js,no_run
const list = document.querySelector("#todo");          // CSS selector, the first match
const item = document.createElement("li");
item.textContent = userInput;                          // safe: always text
item.classList.add("new");
item.dataset.id = "17";                                // <li data-id="17">
list.append(item);
item.remove();
```

`innerHTML` interprets text as HTML. With foreign data, that is an XSS hole. `textContent` never is.

**Live and dead**: `querySelectorAll` gives a snapshot. `element.children` changes along with the tree. If you delete elements while going through it, you skip every second one.

## Events

A click on a button passes through three phases: down from the document to the target (**capture**), at the target, and up again (**bubbling**). So one listener high up can catch the clicks of all children:

```js,no_run
list.addEventListener("click", (e) => {
  const button = e.target.closest("button.delete");    // was it, or was it inside, one?
  if (!button) return;
  button.closest("li").remove();
});
```

This is **event delegation**. One listener instead of a thousand, and it also works for entries that are added later.

- `e.preventDefault()`: not the usual reaction (following a link, sending a form).
- `e.stopPropagation()`: do not go up further. Rarely sensible, since it breaks others' listeners.
- `{ passive: true }`: "I won't prevent scrolling", so scrolling stays smooth.
- `{ signal }`: remove many listeners at once with an `AbortController`.

A small model shows how it works:

```js
class Node_ {
  constructor(name, parent) { Object.assign(this, { name, parent, listeners: [] }); }
  on(f, capture = false) { this.listeners.push({ f, capture }); return this; }
}
function dispatch(target) {
  const path = [];
  for (let n = target; n; n = n.parent) path.push(n);
  const event = { target: target.name, stopped: false, stop() { this.stopped = true; } };
  const run = (nodes, capture) => {
    for (const n of nodes) for (const l of n.listeners)
      if (!event.stopped && l.capture === capture) l.f(event, n.name);
  };
  run([...path].reverse(), true);          // down
  run(path, false);                        // up
}
const log = (text) => (e, here) => console.log(text, "at", here, "for", e.target);
const page = new Node_("page").on(log("capture"), true).on(log("bubble"));
const ul = new Node_("ul", page).on(log("bubble"));
dispatch(new Node_("button", ul).on(log("target")));
```

```output
capture at page for button
target at button for button
bubble at ul for button
bubble at page for button
```

## Reading and writing in turn

If you read `el.offsetWidth` after a change, the browser must do the layout *immediately* to give the right answer. In a loop, that is a disaster (**layout thrashing**):

```js,no_run
for (const el of items) el.style.width = box.offsetWidth + "px";   // layout every time!

const width = box.offsetWidth;                                     // read once
for (const el of items) el.style.width = width + "px";             // then only write
```

First read everything, then write everything.

## Observers

Instead of asking all the time, let yourself be told:

- **IntersectionObserver**: does the element become visible? For loading later and endless lists.
- **ResizeObserver**: does its size change?
- **MutationObserver**: does the tree change?

## `fetch`

```js,no_run
const response = await fetch("/api/orders", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ item: 5, count: 2 }),
  signal: AbortSignal.timeout(5000),
});
if (!response.ok) throw new Error(`server said ${response.status}`);
const order = await response.json();
```

## Address and history

`history.pushState(null, "", "/orders/17")` changes the address without loading, and the `popstate` event announces "back". All client-side routers are built on it. The newer **Navigation API** makes it simpler.

**What a user would want to share or reload belongs in the address**: filters, page, open tab. `URLSearchParams` helps. This state costs nothing, survives a reload, and can be bookmarked.

## Forms

```js,no_run
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const data = Object.fromEntries(new FormData(form));
  submit.disabled = true;                                  // no double order
  try { await send(data); } finally { submit.disabled = false; }
});
```

Always listen to `submit` on the form, and not to `click` on the button: Enter submits as well.

## Web components

Define your own HTML elements:

```js,no_run
customElements.define("time-ago", class extends HTMLElement {
  connectedCallback() {
    const minutes = (Date.now() - new Date(this.getAttribute("at"))) / 60000;
    this.textContent = new Intl.RelativeTimeFormat("en").format(-Math.round(minutes), "minute");
  }
});
```

**Shadow DOM** locks in styles, so that nothing gets in or out. Good for building blocks that must work in *every* framework.

## What else there is

`IndexedDB` (storage), `WebSocket`, `EventSource`, `Notification`, `Clipboard`, `Geolocation`, `Web Audio`, `Canvas`, `WebGPU`, `WebRTC`, `Web Crypto`, `File System Access`, `Intl` (dates, numbers, sorting in all languages: do not write that yourself). Whatever is sensitive needs HTTPS, a permission, and often a click.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Node, element | Anything in the tree; a tag |
| Bubbling, capture | Going up, going down |
| Delegation | One listener for many children |
| Layout thrashing | Alternating between reading and writing |
| Shadow DOM, slot | Enclosed part of the tree; a place for contents |
| Custom element | Element you define yourself |
| Client-side routing | Changing pages without loading |
| Hydration | See the chapter on rendering |

## Exercises

1. Write a to-do list without a framework: add, tick off, delete, filter. The filter in the address, the data in `localStorage`.
2. Load further entries when the end of the list becomes visible.
3. A list with 50,000 rows is slow. What is the basic idea of the solution?

<details><summary>Hints</summary>

1. Hold the state in *one* array, and write `render()`, which shows it completely anew. Then you have invented the basic idea of React.
2. An empty element at the end + `IntersectionObserver`.
3. **Virtualisation**: only the 30 visible rows are in the tree, plus a spacer with the total height.

</details>

## Going deeper

- javascript.info, part 2.
- MDN, "Web APIs". Browse the list once, to know what there is.
