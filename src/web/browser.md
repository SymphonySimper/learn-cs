# How a browser works

A browser is the most complicated program on your computer, next to the operating system itself. It contains a network stack, a compiler, a graphics engine, a database, a sandbox, and three programming languages. If you know what it does, front-end work stops being guesswork.

## From address to picture

```text
URL -> DNS -> TCP/TLS -> HTTP -> bytes
bytes -> HTML parser -> DOM tree ---+
         CSS parser  -> CSSOM ------+-> style -> layout -> paint -> composite -> pixels
         JavaScript  -> changes both
```

This lower row is the **rendering pipeline**. Let us go through it.

**1. Parsing HTML.** The parser makes a tree out of text, the **DOM** (document object model). HTML parsers never fail. For *every* sequence of characters, the standard says exactly which tree arises. That is why sloppy pages work the same everywhere.

A normal `<script>` stops the parser, since it could change the document. So put `defer` on it: load in parallel, run when the document is ready. A *preload scanner* meanwhile runs ahead and already fetches images and scripts.

**2. Parsing CSS.** Gives the **CSSOM**. CSS blocks *painting*: otherwise you would see the page without styles for a moment.

**3. Style.** For each element: which rules match, who wins, what is inherited? Result: a computed value for each property.

**4. Layout** (also called reflow). Where is each box, how large is it? A recursive walk through the tree: widths from top to bottom, heights from bottom to top.

**5. Paint.** A list of drawing commands: rectangle, text, shadow.

**6. Composite.** The page is made of several **layers**. The graphics card puts them together. Scrolling, `transform` and `opacity` need only this step.

## Why this matters

| You change | Needed again |
|---|---|
| `width`, `top`, text | layout + paint + composite |
| `color`, `background` | paint + composite |
| `transform`, `opacity` | **only composite** |

At 60 frames per second there are 16.7 ms for everything. So animate `transform` instead of `left`. The composite step moreover runs on its own thread, and continues smoothly even if JavaScript is busy.

## A toy engine

The core of steps 1 to 4, very small:

```js
function parse(html) {                              // very tame HTML only
  const root = { tag: "root", children: [] }, stack = [root];
  for (const [, close, tag, cls, text] of html.matchAll(/<(\/?)(\w+)(?: class="(\w+)")?>|([^<]+)/g)) {
    const parent = stack.at(-1);
    if (text) { if (text.trim()) parent.children.push({ text: text.trim() }); }
    else if (close) stack.pop();
    else { const node = { tag, cls, children: [] }; parent.children.push(node); stack.push(node); }
  }
  return root.children[0];
}

const rules = [                                      // [selector, specificity, declarations]
  ["div", 1, { padding: 10 }], ["p", 1, { padding: 2 }], [".big", 10, { padding: 20 }],
];
function style(node) {
  if (node.text) return node;
  const matching = rules.filter(([s]) => s === node.tag || s === "." + node.cls).sort((a, b) => a[1] - b[1]);
  node.style = Object.assign({ padding: 0 }, ...matching.map(r => r[2]));
  node.children.forEach(style);
  return node;
}

function layout(node, x, y, width) {                 // widths go down, heights come up
  if (node.text) return Object.assign(node, { x, y, width, height: 16 * Math.ceil(node.text.length * 8 / width) });
  const p = node.style.padding;
  let bottom = y + p;
  for (const c of node.children) bottom += layout(c, x + p, bottom, width - 2 * p).height;
  return Object.assign(node, { x, y, width, height: bottom + p - y });
}
function show(n, depth = 0) {
  console.log(" ".repeat(depth) + (n.tag ?? JSON.stringify(n.text)), `${n.x},${n.y} ${n.width}x${n.height}`);
  n.children?.forEach(c => show(c, depth + 2));
}
show(layout(style(parse('<div><p>Hello</p><p class="big">A somewhat longer text</p></div>')), 0, 0, 200));
```

```output
div 0,0 200x112
  p 10,10 180x20
    "Hello" 12,12 176x16
  p 10,30 180x72
    "A somewhat longer text" 30,50 140x32
```

## Processes

For security, **each site runs in its own process** without rights (**site isolation**). A main process has the windows, the network and the files; a GPU process draws. If one site crashes, or an attacker takes it over, it is locked in.

In each such process there is one **main thread** for JavaScript, style, layout and paint. *One.* If your script computes for 500 ms, nobody can click. This is the most important fact about front-end speed.

## The engines

**Blink** + V8 (Chrome, Edge, Opera, and others), **WebKit** + JavaScriptCore (Safari), **Gecko** + SpiderMonkey (Firefox). Two new ones are being written: Ladybird and Servo.

## Storage in the browser

| | For | Size |
|---|---|---|
| Cookie | login; sent with *every* request | 4 KB |
| `localStorage` | small settings; synchronous, so blocking | ~5 MB |
| IndexedDB | real data, asynchronous | much |
| Cache API | answers, with a service worker | much |

A **service worker** is a script between page and network. It can answer without a connection. The basis of offline applications (**PWA**).

## Developer tools

Learn them as you learn your editor. *Elements* (which CSS wins?), *Network* (what was loaded, when?), *Performance* (what occupied the main thread?), *Sources* (breakpoints, also "pause when this element changes").

## Jargon you can now read

| Term | Meaning |
|---|---|
| DOM, CSSOM | Tree of the document; of the styles |
| Critical rendering path | What is needed before the first picture |
| Reflow, repaint | Layout, paint once more |
| Compositor, layer | Puts the layers together |
| Render-blocking | Holds up the first picture |
| Main thread | Here runs nearly everything |
| Site isolation | One process per site |
| PWA | Web application that can be installed |

## Exercises

1. Why is `<script>` without attributes in the `<head>` slow?
2. Your page animates `left` and stutters. Explain and improve it.
3. Add margins to the toy engine. What happens to two margins one below the other in real CSS?

<details><summary>Answers</summary>

1. The parser stops, waits for the network, runs the script, and then goes on.
2. Each step needs layout and paint on the main thread. Use `transform: translateX()`.
3. They *collapse*: the larger one counts, not the sum.

</details>

## Going deeper

- *Web Browser Engineering*, Panchekha and Harrelson. Free: you build a browser in Python.
- "Inside look at modern web browser", four parts, Chrome developer blog.
- "Let's build a browser engine!", Matt Brubeck, in Rust.
