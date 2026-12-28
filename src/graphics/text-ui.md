# Text, fonts and drawing user interfaces

"Just display a bit of text" is among the hardest tasks in graphics. And a **GUI toolkit** is a small operating system. This chapter shows why, and how one builds a user interface from nothing.

## From character to picture

```text
bytes -> code points -> graphemes -> bidi + line breaks -> shaping -> glyphs -> pixels
```

1. **Encoding**: UTF-8 → code points (from the machine part).
2. **Graphemes**: what a person takes for *one* character. 👩‍🚀 is three code points, é one or two. The cursor must move by graphemes.
3. **Bidi**: Arabic and Hebrew run to the left, numbers in them to the right.
4. **Shaping**: characters → **glyphs** (drawings in the font). It is not 1:1! `fi` becomes one ligature. Arabic letters change shape by neighbour. In Devanagari, vowels move in front. **Kerning** moves `AV` closer together. The library for it is **HarfBuzz**.
5. **Line breaking**: where may one break? Chinese has no spaces, Thai needs a dictionary.
6. **Font fallback**: if the character is missing in the font, find another font.
7. **Rasterise**: outlines from Bézier curves → coverage.

Moral: take a library (`cosmic-text`, `parley`, Pango, DirectWrite, CoreText).

## Glyphs on the screen

Rasterise each glyph once in each size, and collect them in a large texture, the **glyph atlas**. Then text is just many small textured rectangles in *one* draw call.

- **Hinting**: pull stems onto the pixel grid. Important on coarse screens, unnecessary at 200 dpi.
- **Subpixel rendering** (ClearType): use the three coloured strips of a pixel individually. This triples the horizontal resolution, but gives coloured edges. It is dying out.
- **SDF fonts**: store distances instead of coverage, and scale without blur. In games. **MSDF** keeps corners sharp.
- Mix with the right gamma, or else light text on dark looks too bold.

## Layout: line breaking

The *greedy* way fills each line as full as possible. Browsers do that. **Knuth and Plass** (TeX) minimise the raggedness of the *whole paragraph* with dynamic programming:

```rust
fn wrap(words: &[&str], width: usize, best: bool) -> Vec<String> {
    let n = words.len();
    let mut cost = vec![f64::MAX; n + 1];                        // cost of setting words[i..]
    let mut next = vec![n; n + 1];
    cost[n] = 0.0;
    for i in (0..n).rev() {
        let mut length = 0;
        for j in i..n {
            length += words[j].len() + (j > i) as usize;
            if length > width { break; }
            let gap = if j + 1 == n { 0.0 } else { ((width - length) as f64).powi(2) };
            let total = gap + cost[j + 1];
            if !best || total < cost[i] { (cost[i], next[i]) = (total, j + 1); }   // greedy: the last fit
        }
    }
    let (mut lines, mut i) = (vec![], 0);
    while i < n { lines.push(words[i..next[i]].join(" ")); i = next[i]; }
    lines
}

fn main() {
    let words: Vec<&str> = "the quick brown fox jumps over an extraordinarily lazy dog today".split(' ').collect();
    for best in [false, true] {
        println!("{}", if best { "whole paragraph:" } else { "greedy:" });
        for l in wrap(&words, 20, best) { println!("  {l:<20}|"); }
    }
}
```

```output
greedy:
  the quick brown fox |
  jumps over an       |
  extraordinarily lazy|
  dog today           |
whole paragraph:
  the quick brown     |
  fox jumps over an   |
  extraordinarily lazy|
  dog today           |
```

## Two ways to build a GUI

**Retained mode**: a tree of widgets lives in memory, and you change it. Browsers, Qt, GTK, Cocoa and Flutter work like this. Only what changes is drawn again, and it is good for accessibility and complex layout.

**Immediate mode**: you call `if button("Save") { ... }` for each frame. There is no tree, and no state to keep in step. Dear ImGui and egui work like this. It is ideal for tools and debugging menus. The trick is that only *two* pieces of information are remembered:

```rust
#[derive(Default)]
struct Ui { mouse: (i32, i32), down: bool, hot: u32, active: u32 }

impl Ui {
    fn button(&mut self, id: u32, label: &str, x: i32) -> bool {
        let inside = (x..x + label.len() as i32 + 2).contains(&self.mouse.0) && self.mouse.1 == 0;
        if inside { self.hot = id; if self.down && self.active == 0 { self.active = id; } }
        let clicked = !self.down && self.active == id && inside;    // pressed AND released here
        let look = if self.active == id { "pressed" } else if self.hot == id { "hover" } else { "" };
        if !look.is_empty() { println!("   [{label}] {look}{}", if clicked { " -> clicked!" } else { "" }); }
        clicked
    }
    fn end_frame(&mut self) { self.hot = 0; if !self.down { self.active = 0; } }
}

fn main() {
    let (mut ui, mut count) = (Ui::default(), 0);
    let input = [((3, 0), false), ((3, 0), true), ((3, 0), false),       // a proper click
                 ((3, 0), true), ((20, 0), true), ((20, 0), false)];     // press, drag away, release
    for (frame, (mouse, down)) in input.into_iter().enumerate() {
        println!("frame {frame}");
        (ui.mouse, ui.down) = (mouse, down);
        if ui.button(1, "Add", 0) { count += 1; }
        ui.button(2, "Quit", 18);
        ui.end_frame();
    }
    println!("count = {count}");
}
```

```output
frame 0
   [Add] hover
frame 1
   [Add] pressed
frame 2
   [Add] pressed -> clicked!
frame 3
   [Add] pressed
frame 4
   [Add] pressed
   [Quit] hover
frame 5
   [Add] pressed
   [Quit] hover
count = 1
```

**Declarative** (React, SwiftUI, Compose): you write it like immediate mode, and underneath there is a retained tree. This combines the best of both.

## Layout of widgets

A principle from Flutter that is easy to remember: **"Constraints go down, sizes go up, parents set positions."** The parent says "you may be at most this wide", the child answers "then I'm this large", and the parent places it. This takes one pass, so the time is linear. (Taffy is a Rust library for flexbox and grid.)

## What belongs to a real toolkit

- **Input**: focus, Tab order, keyboard shortcuts, drag and drop, touch gestures. An **IME** (input method editor) is needed for entering Chinese and Japanese.
- **Accessibility**: a second tree for screen readers (AccessKit).
- **Text field**: cursor, selection, undo, double click, clipboard, scrolling, bidi. On its own months of work.
- Scale factor, dark mode, animations, several windows.
- Only draw when something changes: battery!

That's why nearly all "small, fast GUI libraries" lack exactly these things.

## Vector graphics on the GPU

Paths with curves on GPUs: triangulate (**tessellation**), stencil tricks, or **compute shaders** that sort paths into tiles (Vello, Pathfinder). User interfaces consist almost only of rectangles with rounded corners, shadows and text. Zed and others draw these as SDF directly, entirely without triangles.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Glyph, font, typeface | Drawing of a character; file; design |
| Shaping, kerning, ligature | Characters → glyphs; spacing of pairs; merged ones |
| Baseline, ascent, descent | Line on which text stands; above, below |
| Grapheme cluster | What a person calls a character |
| Atlas | Many pictures in one texture |
| Hinting | Adapting to the grid |
| Retained / immediate mode | Tree in memory / anew each frame |
| Hit testing | What is under the mouse? |
| Damage region | Part that must be drawn anew |
| IME | Input method for large character sets |

## Exercises

1. Why must a button only count as clicked if the mouse button is both pressed *and* released on it?
2. Extend the `Ui` by a slider.
3. What is `"👩‍🚀".len()` in Rust, and `.chars().count()`? What does the user expect?

<details><summary>Answers</summary>

1. So you can change your mind: move away before releasing.
2. If `active == id`, value = position of the mouse, even if it leaves the slider.
3. 11 bytes, 3 code points, 1 character.

</details>

## Going deeper

- "Text Rendering Hates You", Alexis Beingessner, and "Text Editing Hates You Too", Robert Lord.
- "Immediate-Mode Graphical User Interfaces", Casey Muratori (video).
- Raph Levien's blog (raphlinus.github.io) on fonts and GPU vector graphics.
