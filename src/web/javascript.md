# JavaScript, the good and the odd

Created in ten days in 1995 and never allowed to break anything since then: that explains most of its oddities. Beneath lies a small, elegant language with first-class functions. You already know its concepts from the languages part. Here is what is special about it.

## Values

Primitive: `number` (always a 64-bit float!), `string`, `boolean`, `undefined`, `null`, `bigint`, `symbol`. Everything else is an **object**, and is held by reference.

```js
console.log(0.1 + 0.2, 9007199254740993, 9007199254740993n);
console.log([10, 9, 1].sort(), [10, 9, 1].sort((a, b) => a - b));
console.log(typeof null, NaN === NaN, [] + {}, [1, 2] + [3]);
console.log("5" * 2, "5" + 2, "5" == 5, "5" === 5, null ?? "default", 0 || "default", 0 ?? "default");
console.log({ a: 1 } === { a: 1 });
```

```output
0.30000000000000004 9007199254740992 9007199254740993n
[ 1, 10, 9 ] [ 1, 9, 10 ]
object false [object Object] 1,23
10 52 true false default default 0
false
```

You avoid nearly all of it with a few rules. Always use `===`. Use `const`, or `let` if the value must change, and never `var`. Use `??` rather than `||` for default values. Send large IDs from the server as strings. Give `sort` a compare function.

False are: `false, 0, 0n, "", null, undefined, NaN`. Everything else is true, including `[]` and `"0"`.

## Functions and closures

```js
function counter() {
  let n = 0;                          // lives on because the function below needs it
  return { up: () => ++n, get value() { return n; } };
}
const a = counter(), b = counter();
a.up(); a.up(); b.up();
console.log(a.value, b.value);

const debounce = (f, ms) => { let t; return (...args) => { clearTimeout(t); t = setTimeout(f, ms, ...args); }; };
const search = debounce(q => console.log("searching for", q), 20);
search("r"); search("ru"); search("rust");   // only the last one is carried out
```

```output
2 1
searching for rust
```

## `this`

In most languages, `this` belongs to the method. In JavaScript it is determined by the **call**:

```js
class Button {
  label = "Save";
  plain() { return this?.label; }
  arrow = () => this.label;
}
const b = new Button();
const { plain, arrow } = b;
console.log(b.plain(), plain(), arrow());
```

```output
Save undefined Save
```

`b.plain()`: `this` is what stands before the dot. Detached, it is `undefined`. An **arrow function** has no `this` of its own, but takes that of its surroundings. So use arrows for callbacks.

## Prototypes

An object has a hidden reference to another, its **prototype**. If a property is missing, the search goes on there, and so on. `class` is a more pleasant notation for it.

```js
const animal = { speak() { return `${this.name} says ${this.sound}`; } };
const cat = Object.create(animal, { name: { value: "Mia" }, sound: { value: "meow" } });
console.log(cat.speak(), Object.hasOwn(cat, "speak"));
class Dog { constructor() { this.name = "Rex"; } speak() { return "woof"; } }
console.log(new Dog().speak === Dog.prototype.speak);
```

```output
Mia says meow false
true
```

The method exists once, however many dogs there are.

## Everyday tools

```js
const orders = [{ who: "ada", sum: 50 }, { who: "bob", sum: 20 }, { who: "ada", sum: 30 }];
const totals = Object.entries(Object.groupBy(orders, o => o.who))
  .map(([who, list]) => ({ who, total: list.reduce((s, o) => s + o.sum, 0) }))
  .toSorted((x, y) => y.total - x.total);
console.log(totals);

const { who, ...rest } = orders[0];                      // take apart
const changed = { ...orders[0], sum: 60 };               // a changed copy
console.log(who, rest, changed.sum, orders[0].sum, orders[9]?.who);

function* naturals() { for (let i = 1; ; i++) yield i; } // lazy, infinite
console.log(naturals().filter(n => n % 7 === 0).take(3).toArray());
console.log(new Set([1, 1, 2]).size, new Map([["k", 1]]).get("k"));
```

```output
[ { who: 'ada', total: 80 }, { who: 'bob', total: 20 } ]
ada { sum: 50 } 60 50 undefined
[ 7, 14, 21 ]
2 1
```

`{...x}` copies only the top level. For a deep copy, use `structuredClone(x)`.

Does a method change the array or make a copy? `push, sort, splice, reverse` change the array. `map, filter, slice, toSorted, with` give a new one.

## Errors

```js
class NotFound extends Error { name = "NotFound"; }
function load(id) { throw new NotFound(`no order ${id}`, { cause: "deleted yesterday" }); }
try { load(7); }
catch (e) {
  if (!(e instanceof NotFound)) throw e;                 // only what I understand
  console.log(e.name, "|", e.message, "|", e.cause);
}
```

```output
NotFound | no order 7 | deleted yesterday
```

## Modules

```js,no_run
import { sum } from "./math.js";          // static: a bundler can see what is used
export function twice(x) { return sum(x, x); }
const { draw } = await import("./chart.js");   // only when needed
```

The older form is CommonJS: `require`, `module.exports`. The mixture of both explains many strange error messages in Node.

**npm** installs packages. `package.json` says what is wanted, and the lock file what exactly was installed (commit it!). `^1.4.2` permits everything below 2.0.0.

## Where it runs

The **browser** offers the DOM and `fetch`. **Node.js, Deno and Bun** offer files, network and processes. The language is the same, and the surroundings are not.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Truthy, falsy | Counts as true / false |
| Coercion | Automatic conversion |
| Hoisting, TDZ | Declaration takes effect earlier; `let` before its line is an error |
| Closure | Function with its surroundings |
| Prototype chain | Search path for properties |
| Spread, rest, destructuring | `...x`; taking apart |
| Debounce / throttle | Only after a pause / at most every n ms |
| ESM, CJS | New and old module system |
| Polyfill | Adding a missing function |
| ECMAScript, TC39 | The standard; the committee |

## Exercises

1. What does `[1, 2, 3].map(parseInt)` give, and why?
2. Write `memo(f)`, which remembers results.
3. Write `throttle`.

<details><summary>Answers</summary>

1. `[1, NaN, NaN]`. `map` also passes the index, and `parseInt` takes it as the number base.
2. `const memo = f => { const m = new Map(); return x => { if (!m.has(x)) m.set(x, f(x)); return m.get(x); }; };`
3. `const throttle = (f, ms) => { let last = -Infinity; return (...a) => { const now = performance.now(); if (now - last >= ms) { last = now; f(...a); } }; };`

</details>

## Going deeper

- *Eloquent JavaScript*, Marijn Haverbeke. Free online.
- javascript.info; MDN for looking up.
- *You Don't Know JS Yet*, Kyle Simpson: for all the odd corners.
