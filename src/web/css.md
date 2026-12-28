# CSS: cascade, layout and responsive design

CSS has the reputation of being unpredictable. It is not. It follows a handful of rules that hardly anyone has read. This chapter is about them.

## Who wins? The cascade

If several rules set the same property on the same element, it is decided in this order:

1. **Origin and importance**: `!important`, then author's styles, then the browser's own.
2. **Layers** (`@layer`): later ones win. Everything outside of layers beats them.
3. **Specificity**: how precise is the selector?
4. **Order**: if all else is equal, the later rule wins.

Specificity is three numbers, compared from left to right: IDs, then classes (and attributes, `:hover`), then elements.

```js
function specificity(selector) {
  const count = re => (selector.match(re) ?? []).length;
  return [count(/#[\w-]+/g), count(/\.[\w-]+|\[[^\]]+\]|:(?!:)[\w-]+/g), count(/(^|[\s>+~])[a-z]\w*/g)];
}
const compare = (a, b) => a.map((x, i) => x - b[i]).find(d => d !== 0) ?? 0;

const rules = ["p", ".note", "article p.note", "#main p", "a:hover"];
rules.sort((a, b) => compare(specificity(a), specificity(b)));
for (const r of rules) console.log(specificity(r).join("-"), r);
```

```output
0-0-1 p
0-1-0 .note
0-1-1 a:hover
0-1-2 article p.note
1-0-1 #main p
```

One ID beats a hundred classes. So avoid IDs in CSS, and keep selectors flat: one class is enough. `:where(...)` always counts 0. If you reach for `!important`, an earlier mistake is being covered up.

**Inheritance**: properties of text (`color`, `font`) go down to the children. Those of boxes (`border`, `padding`) don't.

## The box

```text
+----------- margin -----------+     outside: distance to others
|  +-------- border --------+  |
|  |  +---- padding -----+  |  |     inside: distance to the contents
|  |  |     content      |  |  |
```

By default, `width` means only the *content*. Everybody switches this off:

```css
*, *::before, *::after { box-sizing: border-box; }
```

Vertical margins of neighbours **collapse**: 20 and 30 give 30. Not in flex or grid, so use `gap` there.

## Flow, flex, grid

**Normal flow**: blocks beneath each other, text in lines. Surprisingly much is already right without anything.

**Flexbox** arranges things in *one* direction. Use it for a toolbar or a row of buttons.

```css
.bar { display: flex; gap: 1rem; align-items: center; }
.bar .search { flex: 1; }          /* takes the remaining space */
.bar .logout { margin-left: auto; } /* pushes itself to the right */
```

`flex: 1` = `grow 1, shrink 1, basis 0`. There is a famous problem with it: a long text makes the row wider than its container. The cause is `min-width: auto`, which stops an item from getting smaller than its contents. To fix it, set `min-width: 0` on the child.

**Grid**: *two* directions.

```css
.page  { display: grid; grid-template: "head head" auto "side main" 1fr / 15rem 1fr; }
.cards { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fill, minmax(16rem, 1fr)); }
```

The last line is a responsive gallery without a single media query. `fr` is a share of the remaining space.

Centring, for decades a joke: `display: grid; place-items: center;`.

## Position

- `relative`: shifted, but its place remains.
- `absolute`: out of the flow, relative to the next *positioned* ancestor.
- `fixed`: placed relative to the window.
- `sticky`: normal, until it hits the edge. (Doesn't work if an ancestor has `overflow: hidden`.)

**`z-index: 9999` does not help**? Then the element is in another **stacking context**. `transform`, `opacity < 1`, `filter` and others open a new one. Within it, everything stays together. Like folders: a sheet in the lower folder never gets above the upper folder. For dialogs and menus, use `<dialog>` and `popover`; they are drawn in the *top layer*, above everything.

## Units

- `rem`: relative to the basic font size. Use it for almost everything, since it respects the user's settings.
- `em`: relative to the element's own font size. Use it, for example, for the padding of a button.
- `%`, `fr`: a share of the parent. `ch`: the width of a "0". `max-width: 65ch` gives readable lines of text.
- `dvh`: height of the window, right on phones as well, where bars slide in and out.
- `clamp(1rem, 2vw + .5rem, 1.5rem)`: fluid between limits.

## Responsive

Begin with the small screen, and add for larger ones:

```css
.layout { display: grid; gap: 1rem; }
@media (width >= 50rem) { .layout { grid-template-columns: 15rem 1fr; } }

.card-area { container-type: inline-size; }
@container (width >= 30rem) { .card { display: flex; } }   /* asks about the container, not the window */
```

Choose breakpoints by where the *content* breaks, and not by devices.

## Variables and themes

```css
:root { color-scheme: light dark; --accent: oklch(55% 0.2 260); }
body  { background: light-dark(white, #181818); color: light-dark(#111, #eee); }
.btn  { background: var(--accent); }
.btn:hover { background: color-mix(in oklch, var(--accent), black 15%); }
```

Custom properties are inherited and can be changed at run time. **oklch** describes colours as people see them: equal lightness really looks equally bright.

## New things that replace JavaScript

`:has()` (select by content: `form:has(:invalid)`), nesting, `@starting-style`, scroll-driven animations, anchor positioning, view transitions, `@scope`. Check on *Baseline* (MDN) whether it is widely available.

## Order in large projects

CSS is global: every rule can hit everything. Solutions: conventions (BEM: `.card__title--big`), scoped styles (Svelte, Vue, CSS Modules), or **utility classes** (Tailwind: `class="flex gap-4"`). The last one looks wild, but you never delete anything out of fear, and the file stops growing.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Specificity | Weight of a selector |
| Cascade | Procedure by which one rule wins |
| Containing block | To what `%` and `absolute` refer |
| Stacking context, top layer | Group in the depth; above everything |
| BFC | Block formatting context: its own area for margins and floats |
| Intrinsic size | Size from the content (`min-content`, `max-content`) |
| Container query | Asks about the size of the container |
| Design token | Named value for colour, distance … |
| FOUC, CLS | Flash without styles; jumping around |

## Exercises

1. Which wins: `.a .b .c { color: red }` or `#x { color: blue }`? And `:where(#x)`?
2. Build a page: header, sidebar on the left, main, footer always at the bottom, a single column on phones. Without a framework.
3. A tooltip gets cut off at the edge of a card. Why?

<details><summary>Answers</summary>

1. The ID. `:where(#x)` counts 0 and loses.
2. `body { min-height: 100dvh; display: grid; grid-template-rows: auto 1fr auto; }`, and inside it a grid for sidebar and main with a media query.
3. The card has `overflow: hidden`. Put the tooltip in the top layer with `popover`.

</details>

## Going deeper

- *Every Layout*, Pickering and Bell: think in rules, not in pixels.
- web.dev "Learn CSS"; Josh Comeau's articles on stacking contexts and flexbox.
- Flexbox Froggy and Grid Garden for playing.
