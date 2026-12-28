# HTML and accessibility

HTML says what something **means**: this is a heading, this is a button. What it looks like is the business of CSS. If you take this seriously, you get keyboard operation, screen readers, search engines and mobile phones nearly for free.

## A whole page

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Tea shop</title>
  <link rel="stylesheet" href="/style.css">
  <script src="/app.js" defer></script>
</head>
<body>
  <header><nav aria-label="Main"><a href="/">Home</a> <a href="/teas">Teas</a></nav></header>
  <main>
    <h1>Our teas</h1>
    <article>
      <h2>Assam</h2>
      <img src="assam.avif" alt="Dark tea in a glass" width="400" height="300" loading="lazy">
      <p>Strong and malty.</p>
      <button type="button">Add to basket</button>
    </article>
  </main>
  <footer><small>© Tea shop</small></footer>
</body>
</html>
```

Each line in `<head>` has its reason. Without `viewport`, phones pretend to be 980 pixels wide. Without `charset`, special characters break. With `width` and `height`, the browser reserves the space, and nothing jumps when the picture arrives.

## Meaningful elements

| Instead of | Take | Because |
|---|---|---|
| `<div onclick>` | `<button>` | can be focused, reacts to Enter and Space, is announced as a button |
| `<span class="link">` | `<a href>` | open in a new tab, copy the address |
| `<div class="title">` | `<h1>`–`<h6>` | screen reader users jump from heading to heading |
| `<div>` everywhere | `<main> <nav> <article> <section>` | landmarks |
| self-built overlay | `<dialog>` | focus stays inside, Escape closes |
| self-built accordion | `<details>` | without JavaScript |

The rule: **`<a>` goes somewhere, `<button>` does something.**

## Forms

Forms work without any JavaScript, for thirty years already:

```html
<form action="/orders" method="post">
  <label for="email">E-mail</label>
  <input id="email" name="email" type="email" autocomplete="email" required
         aria-describedby="email-help">
  <p id="email-help">Only for the receipt.</p>

  <label>Quantity <input name="count" type="number" min="1" max="100" value="1"></label>

  <fieldset>
    <legend>Shipping</legend>
    <label><input type="radio" name="ship" value="normal" checked> Normal</label>
    <label><input type="radio" name="ship" value="fast"> Fast</label>
  </fieldset>
  <button>Order</button>
</form>
```

- Every field has a `<label>`. A `placeholder` is not a label: it disappears when typing.
- The right `type` brings the right keyboard on the phone.
- `autocomplete` helps everyone, and password managers most.
- `required`, `min`, `pattern` check in the browser. **Check on the server again.**

## Accessibility

About every sixth person has a disability. In addition: a broken arm, bright sun, a noisy train, old age. Accessibility (**a11y**) is for everyone, sooner or later. In many countries it is also the law (in the EU for many services since June 2025).

Browsers build a second tree beside the DOM, the **accessibility tree**, with *role*, *name* and *state* of each element. That is what a screen reader reads. The right HTML yields the right tree.

**ARIA** attributes add what HTML cannot say. First rule of ARIA: don't use it if there is an HTML element for it. ARIA only changes what is *announced*, and not the behaviour. `<div role="button">` still doesn't react to Enter.

What you should check every time:

1. **Keyboard**: put the mouse away. Can you reach everything with Tab, and always *see* where you are? (Never write `outline: none` without a replacement.)
2. **Contrast** must be at least 4.5:1 for text.
3. **Alternative text** for images. For purely decorative ones `alt=""`.
4. **Not by colour alone**: red/green says nothing to every twelfth man.
5. **Zoom** to 200%: is everything still readable?
6. **Headings** in a sensible order.
7. `prefers-reduced-motion`: animations make some people ill.
8. Changes without a page load: `aria-live` announces them; move the focus sensibly.

Contrast can be calculated:

```js
function luminance(hex) {
  const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map(c => c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);   // undo gamma
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;                              // the eye likes green
}
function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}
for (const [text, back] of [["#000000", "#ffffff"], ["#777777", "#ffffff"], ["#999999", "#ffffff"]]) {
  const c = contrast(text, back);
  console.log(text, c.toFixed(2), c >= 4.5 ? "ok" : "too weak");
}
```

```output
#000000 21.00 ok
#777777 4.48 too weak
#999999 2.85 too weak
```

Tools (axe, Lighthouse) find about a third of the problems. The rest you find with the keyboard and with a real screen reader (NVDA, VoiceOver). Try it once for ten minutes, with the screen switched off.

## For machines

`<title>` and `<meta name="description">` appear in search results. **Open Graph** tags determine the preview in chats. **JSON-LD** says "this is a recipe, 30 minutes". `<link rel="canonical">` names the real address in case of duplicates.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Semantic HTML | Elements by meaning |
| Void element | One without contents, such as `<img>` |
| Attribute / property | In the text / on the object in the DOM |
| Landmark | Region that can be jumped to |
| a11y, WCAG | Accessibility; the guidelines (A, AA, AAA) |
| ARIA | Additional roles and states |
| Focus trap | Focus stays in the dialog |
| Progressive enhancement | Basis works without JS, more on top |

## Exercises

1. What is wrong? `<div class="btn" onclick="save()"><img src="disk.png"></div>`
2. Build a form for an address that works entirely without a mouse and without JavaScript.
3. Go through a page you use daily with only the keyboard. Write down three problems.

<details><summary>Answers</summary>

1. Cannot be focused, no keyboard, no role, no name. Better: `<button type="button"><img src="disk.png" alt="Save"></button>`.

</details>

## Going deeper

- MDN, "HTML elements reference" and "Accessibility".
- *Inclusive Components*, Heydon Pickering.
- ARIA Authoring Practices Guide: patterns for tabs, menus and more.
