# Interfaces for people

"User error" is usually a design error. If a door has a handle and you have to push it, then you're not stupid; the door is wrong. This chapter gives programmers the few ideas that make the biggest difference.

## Don Norman's words

- **Affordance**: what does the thing allow? A handle allows pulling.
- **Signifier**: how can you *see* that? Underlined blue text says "click me".
- **Mapping**: does the arrangement match the effect? Four hobs in a square, four knobs in a row: which one belongs to which?
- **Feedback**: has something happened?
- **Conceptual model**: which picture does the user have of how it works? If it doesn't match the real one, everything goes wrong. (Is the file "in the cloud", or on the device?)

Two gulfs: **execution** ("how do I do it?") and **evaluation** ("what has just happened?").

## What people are like

- They don't read, they **skim**.
- They choose not the best, but the *first adequate* option.
- They want to get their thing done, not use your program.
- **Working memory** holds about four things. So let them *recognise* rather than *remember*.
- **Habit** wins: users spend most of their time on *other* sites (Jakob's law). Be original in the content, not with the "save" button.

## Two laws that you can calculate with

**Fitts**: time to hit a target grows with distance and falls with size:

\\[ T = a + b \log_2\left(\frac{D}{W} + 1\right) \\]

Large targets, short distances. The screen edge is infinitely large, since the cursor stops there.

**Hick**: the time for deciding grows with the logarithm of the number of choices (if they're ordered).

```python
import math
def fitts(distance, width, a=0.1, b=0.15): return a + b * math.log2(distance / width + 1)     # seconds, typical constants
for name, d, w in [("small icon, far away", 900, 16), ("large button, far away", 900, 120), ("context menu at the cursor", 30, 24)]:
    print(f"{name:<28}{fitts(d, w):.2f} s")

# KLM: predict an expert's time by adding up actions
cost = {"K": 0.2, "P": 1.1, "H": 0.4, "M": 1.35, "B": 0.1}     # key, point, hand to the mouse, think, click
for name, actions in {"menu: Edit > Copy": "HMPBPBH", "Ctrl+C": "MKK"}.items():
    print(f"{name:<28}{sum(cost[a] for a in actions):.2f} s")
```

```output
small icon, far away        0.98 s
large button, far away      0.56 s
context menu at the cursor  0.28 s
menu: Edit > Copy           4.55 s
Ctrl+C                      1.75 s
```

## Response times

| | |
|---|---|
| 100 ms | feels immediate |
| 1 s | train of thought is kept |
| 10 s | attention is gone |

If it takes over 1 second, show something. If it takes over 10, show progress with an estimate, and a "cancel".

## Dealing with errors

In this order:

1. **Make it impossible.** Date picker rather than free text.
2. **Undo.** Better than "Are you sure?", which everybody clicks away without reading.
3. **Accept generously.** Spaces in the card number? Remove them yourself.
4. **Say it clearly**: what happened, why, *what now*. Beside the field, in the person's language, without blame, without losing their input.

"Error 0x80070057" is an insult.

## Layout

- **Closeness**: what belongs together stands together. White space groups better than lines.
- **Alignment**: a few invisible lines.
- **Contrast**: there should be *one* most important thing per screen.
- **Repetition**: same things look the same.
- Type: 45–75 characters per line, line spacing 1.5, two sizes are often enough.
- **Colour** never as the only sign (8% of men see red and green poorly).

Design in grey first. If it doesn't work then, colour won't save it.

## Text is interface

"Save changes" / "Discard" rather than "OK" / "Cancel". Verbs on buttons. Short words. An empty page is an opportunity: say what will appear here, and how to begin.

## Accessibility

A fifth of people have some disability, and everyone at times: bright sun, broken arm, baby in the other. Usable by keyboard, real HTML elements, sufficient contrast, captions, no flashing, respects "reduced motion". What helps some nearly always helps everyone (kerbs: wheelchairs, prams, suitcases).

## Finding out

**You're not your user.** Programmers are the worst test subjects for their own programs.

- **Usability test**: five people, *one* task ("Book a train to Hamburg"), have them think aloud, *be silent*. Five find most of the serious problems. (Nielsen)
- **Interviews**: ask about the past, "When was the last time you …? What did you do?" Not: "Would you use it?" To that everyone says yes out of politeness.
- **Paper prototypes**: ten minutes. On something that looks unfinished, people dare to criticise.
- **Numbers** say *what* happens. Conversations say *why*.

## Honesty

**Dark patterns**: hidden costs, unsubscribing in seven steps, preselected ticks, guilt ("No, I don't want to save money"). They increase the number this quarter, and destroy trust. Many are now illegal (EU: DSA, GDPR). You're the one who builds it. You may say no.

## Jargon you can now read

| Term | Meaning |
|---|---|
| UX, UI | The whole experience; the surface |
| Affordance, signifier | What's possible; what shows it |
| Wireframe, mock-up, prototype | Sketch; picture; can be clicked |
| Information architecture | How content is divided and named |
| Design system | Common components and rules |
| Progressive disclosure | Show rare things only when needed |
| Modal | Blocks everything else |
| Empty state | What you see without data |
| Heuristic evaluation | Experts check against rules |
| Microcopy | The small texts |

## Exercises

1. Find a bad door, a bad stove or a bad form. Name what's missing with Norman's words.
2. Watch one person using your program. Fifteen minutes. Say nothing.
3. Take the five most frequent error messages in your code, and rewrite them.

## Going deeper

- *The Design of Everyday Things*, Don Norman. You'll never look at doors the same way again.
- *Don't Make Me Think*, Steve Krug. Readable in two hours.
- *Refactoring UI*, Wathan and Schoger: layout for programmers.
- *The Mom Test*, Rob Fitzpatrick: asking the right questions.
- "Ten Usability Heuristics", Jakob Nielsen.
