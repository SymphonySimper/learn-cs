# TypeScript

TypeScript is JavaScript with types that disappear before running. The compiler checks, removes the types, and what is left is ordinary JavaScript. Of all the tools for the front end, it is the one with the best ratio of use to effort.

## The basics

```ts
type Order = { id: number; item: string; note?: string };        // ? may be missing

function total(orders: Order[], price: (item: string) => number): number {
  return orders.reduce((sum, o) => sum + price(o.item), 0);
}
total([{ id: 1, item: "tea" }], (item) => item.length);          // the type of item is inferred
```

Annotate the boundaries (parameters, exports) and leave the rest to inference.

**Structural**: what counts is the form, not the name. Anything with a suitable `id` and `item` is an `Order`. (Rust and Java are *nominal*.)

## Unions and narrowing

This is the heart of the language:

```ts
type Shape =
  | { kind: "circle"; r: number }
  | { kind: "rect"; w: number; h: number };

function area(s: Shape): number {
  switch (s.kind) {
    case "circle": return Math.PI * s.r ** 2;       // here TypeScript knows: circle
    case "rect":   return s.w * s.h;
    default: {
      const missed: never = s;                       // error as soon as a new kind is added
      return missed;
    }
  }
}
```

These are the sum types from the languages part. The compiler follows the control flow: after `if (x !== null)`, `x` is no longer null.

The most important use is **making impossible states impossible**:

```ts
type Bad = { loading: boolean; data?: string; error?: Error };    // loading and error at the same time?

type Loaded =
  | { state: "loading" }
  | { state: "ok"; data: string }
  | { state: "failed"; error: Error };
```

## `unknown`, `any`, `never`

- `any` switches the check off and spreads like a disease.
- `unknown`: "I don't know, check first". This is the right type for data from outside.
- `never`: a value that cannot exist.

## Generics

```ts
function groupBy<T, K extends string>(list: T[], key: (item: T) => K): Partial<Record<K, T[]>> {
  const out: Partial<Record<K, T[]>> = {};
  for (const item of list) (out[key(item)] ??= []).push(item);
  return out;
}
const byParity = groupBy([1, 2, 3], (n) => (n % 2 ? "odd" : "even"));   // { odd?: number[]; even?: number[] }
```

## Computing with types

The type system is itself a small functional language (and Turing complete, by accident):

```ts
type User = { id: number; name: string; email: string };
type Draft = Omit<User, "id">;                       // without id
type Patch = Partial<Draft>;                         // everything optional
type Keys = keyof User;                              // "id" | "name" | "email"
type Getters<T> = { [K in keyof T & string as `get${Capitalize<K>}`]: () => T[K] };
type Unwrap<T> = T extends Promise<infer U> ? U : T;

const g: Getters<Pick<User, "name">> = { getName: () => "Ada" };
const n: Unwrap<Promise<number>> = 5;

const sizes = ["s", "m", "l"] as const;
type Size = (typeof sizes)[number];                  // "s" | "m" | "l"
```

For libraries, a gift. In application code, be sparing: if nobody can read the type any more, it has failed.

## The hole at the boundary

At run time there are no types. `JSON.parse` and `response.json()` return `any`, and `as Order` is an *assertion* and not a check. So check foreign data at the entrance:

```js
const string = v => { if (typeof v !== "string") throw new Error(`expected string, got ${typeof v}`); return v; };
const number = v => { if (typeof v !== "number") throw new Error(`expected number, got ${typeof v}`); return v; };
const array = item => v => { if (!Array.isArray(v)) throw new Error("expected array"); return v.map(item); };
const object = shape => v => Object.fromEntries(Object.entries(shape).map(([k, check]) => {
  try { return [k, check(v?.[k])]; } catch (e) { throw new Error(`${k}: ${e.message}`); }
}));

const order = object({ id: number, lines: array(object({ item: string })) });
console.log(order(JSON.parse('{"id": 1, "lines": [{"item": "tea"}], "extra": true}')));
try { order(JSON.parse('{"id": 1, "lines": [{"item": 5}]}')); } catch (e) { console.log(e.message); }
```

```output
{ id: 1, lines: [ { item: 'tea' } ] }
lines: item: expected string, got number
```

Libraries such as **Zod** and **Valibot** do this, and derive the TypeScript type from it: one definition for both.

## Other tricks

**Branded types** against mix-ups:

```ts
type UserId = string & { readonly __brand: "UserId" };
type OrderId = string & { readonly __brand: "OrderId" };
declare function cancel(id: OrderId): void;
declare const user: UserId;
// @ts-expect-error a user is not an order
cancel(user);
```

**`satisfies`** checks without widening the type:

```ts
const colours = { red: "#f00", blue: "#00f" } satisfies Record<string, `#${string}`>;
colours.red;      // still known precisely; colours.green would be an error
```

## Settings

`"strict": true`, always. In addition, `noUncheckedIndexedAccess` (`list[5]` may be missing). Build tools remove types quickly, *without* checking; so run `tsc --noEmit` separately in CI. Node itself can run simple `.ts` files by now.

TypeScript is deliberately **unsound**: there are places where the type is wrong, since convenience was more important. So it is a strong safety net, but not a proof.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Structural / nominal | By form / by name |
| Discriminated union | Union with a distinguishing field |
| Narrowing, type guard | Restricting the type; the check for it |
| Exhaustiveness | All cases handled |
| Mapped / conditional type | Loop / condition over types |
| Type erasure | Types disappear when compiling |
| `.d.ts`, DefinitelyTyped | Types for JavaScript libraries; collection (`@types/...`) |
| Branded type | Made distinguishable artificially |

## Exercises

1. Write a type for an API result: either `data` or `error`, never both, never neither.
2. What is the type of `Object.keys(user)`? Why not `keyof User`?
3. Write `type DeepReadonly<T>`.

<details><summary>Answers</summary>

1. `type Result<T> = { ok: true; data: T } | { ok: false; error: string }`.
2. `string[]`. Because of structural typing, the object may have more fields than the type says.
3. `type DeepReadonly<T> = T extends (...a: any[]) => any ? T : T extends object ? { readonly [K in keyof T]: DeepReadonly<T[K]> } : T;`

</details>

## Going deeper

- *Effective TypeScript*, Dan Vanderkam.
- The official handbook.
- type-challenges (GitHub) for playing with the type system.
