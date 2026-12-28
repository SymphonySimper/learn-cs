# State machines and automata, step by step

"State machine" sounds like a device. It's really a *way of describing* something, and you already know dozens of them: a door, a lift, a phone, an order in a shop. This chapter begins with a turnstile and ends with what people mean by **automata theory**. The [next one](automata.md) goes on from there, faster.

## The turnstile

At the entrance to the underground stands a turnstile. It's locked. Put in a coin, and it unlocks. You push through, and it locks again behind you.

That's a state machine. Complete. It consists of:

- **States**: what it can *be*. Here: *locked*, *unlocked*. It's always in **exactly one** of them.
- **Events**: what can *happen*. Here there are two: *coin* and *push*.
- **Transitions**: the rules. "If you're *locked* and a *coin* comes, become *unlocked*."
- A **start state**: *locked*.

As a drawing, states are circles and transitions are arrows:

```text
                  coin
        ┌───────────────────┐
        │                   ▼
   ( locked )          ( unlocked )
        ▲                   │
        └───────────────────┘
                  push
```

But that's not all. What if somebody pushes while it's locked? Nothing happens; it stays locked. And a second coin when it's already unlocked? The coin is lost, and it stays unlocked. To be sure of forgetting nothing, write a **table**, with every state against every event:

| now in | coin | push |
|---|---|---|
| **locked** | → unlocked | → locked (doesn't move) |
| **unlocked** | → unlocked (coin lost) | → locked |

Each field must be filled. *This is the real benefit*: the table asks you questions you hadn't thought of.

In code, the table is simply a table:

```c
#include <stdio.h>

enum State { LOCKED, UNLOCKED };
enum Event { COIN, PUSH };

const char *state_name[] = {"locked", "unlocked"};
const char *event_name[] = {"coin", "push"};

enum State next[2][2] = {
    /*              COIN      PUSH   */
    /* LOCKED   */ {UNLOCKED, LOCKED},
    /* UNLOCKED */ {UNLOCKED, LOCKED},
};

int main(void) {
    enum Event day[] = {PUSH, COIN, PUSH, PUSH, COIN, COIN, PUSH};
    enum State now = LOCKED;
    for (int i = 0; i < 7; i++) {
        enum State then = next[now][day[i]];
        printf("%-8s --%s--> %s\n", state_name[now], event_name[day[i]], state_name[then]);
        now = then;
    }
}
```

```output
locked   --push--> locked
locked   --coin--> unlocked
unlocked --push--> locked
locked   --push--> locked
locked   --coin--> unlocked
unlocked --coin--> unlocked
unlocked --push--> locked
```

The whole "machine" is the line `next[now][event]`: *where am I, what's happening, so where do I go?* Every state machine in the world does this.

## What exactly is a state?

A state is **everything you need to know about the past to decide what happens next**. It holds no more than that.

The turnstile doesn't need to know how many people went through today, or who. Only: *has somebody paid and not yet gone through?* Yes or no, so two states.

If you're looking for the states of something, ask: *when does the same event have a different effect?* A push sometimes does something and sometimes doesn't. So there must be at least two states.

## Why bother? The mess with flags

This is how it usually looks in real programs:

```text
isLoading = false, isError = false, hasData = false, isRetrying = false
```

Four yes/no values make 2 × 2 × 2 × 2 = **16** combinations. What does "loading *and* error *and* has data" mean? Nothing. But it *can* happen, and then you see an error message on top of the data, with a spinner that never stops.

Think it through as a state machine, and there are four states:

```text
             fetch              arrived
  ( idle ) ───────→ ( loading ) ───────→ ( done )
                      ▲      │
                retry │      │ failed
                      │      ▼
                     ( error )
```

The nonsensical combinations are gone. They can't be *written down* any more. This is the main reason why experienced people say "make that a state machine".

## A real one: an order

Real ones also *do* something at a transition (**action**), and some transitions have a condition (**guard**). An event that makes no sense in this state is *refused*.

```text
             pay              ship                deliver
 ( new ) ─────────→ ( paid ) ─────────→ ( shipped ) ─────────→ ( delivered )
    │                  │
    │ cancel           │ cancel: refund the money
    ▼                  ▼
 ( cancelled ) ←───────┘
```

You can see at a glance: once shipped, it can't be cancelled. There is no arrow, so it is not possible.

```c
#include <stdio.h>

enum State { NEW, PAID, SHIPPED, DELIVERED, CANCELLED };
enum Event { PAY, SHIP, DELIVER, CANCEL };
const char *state_name[] = {"new", "paid", "shipped", "delivered", "cancelled"};
const char *event_name[] = {"pay", "ship", "deliver", "cancel"};

/* gives back 1 if the event was allowed, and changes the state */
int handle(enum State *s, enum Event e) {
    switch (*s) {
    case NEW:
        if (e == PAY)    { *s = PAID; return 1; }
        if (e == CANCEL) { *s = CANCELLED; return 1; }
        break;
    case PAID:
        if (e == SHIP)   { *s = SHIPPED; return 1; }
        if (e == CANCEL) { printf("  (refund the money)\n"); *s = CANCELLED; return 1; }     /* an action */
        break;
    case SHIPPED:
        if (e == DELIVER) { *s = DELIVERED; return 1; }
        break;
    case DELIVERED: case CANCELLED:                      /* final states: nothing leads out */
        break;
    }
    return 0;
}

void play(const char *title, const enum Event *events, int n) {
    enum State s = NEW;
    printf("%s\n", title);
    for (int i = 0; i < n; i++) {
        enum State before = s;
        if (handle(&s, events[i])) printf("  %s --%s--> %s\n", state_name[before], event_name[events[i]], state_name[s]);
        else printf("  %s: \"%s\" refused\n", state_name[s], event_name[events[i]]);
    }
}

int main(void) {
    play("normal", (enum Event[]){PAY, SHIP, DELIVER}, 3);
    play("changed her mind", (enum Event[]){PAY, CANCEL, SHIP}, 3);
    play("too late", (enum Event[]){PAY, PAY, SHIP, CANCEL}, 4);
}
```

```output
normal
  new --pay--> paid
  paid --ship--> shipped
  shipped --deliver--> delivered
changed her mind
  new --pay--> paid
  (refund the money)
  paid --cancel--> cancelled
  cancelled: "ship" refused
too late
  new --pay--> paid
  paid: "pay" refused
  paid --ship--> shipped
  shipped: "cancel" refused
```

Notice "pay" a second time in the last case. A double click, or a message that was delivered twice. The machine refuses it without anyone having thought of double clicks: from *paid*, there's no arrow "pay".

Should you use a table or a `switch`? They're the same. A table is shorter if there are only transitions, and a `switch` is more pleasant if actions and conditions are involved.

## Machines that read

Now comes the step to *automata*. So far events were coins and clicks. What if the events are **letters**? Then the machine reads a text, letter by letter, and at the end is in some state. And if we mark some states as "good", it answers a question: **does this text have the right form?**

Question: is this a valid number, such as `42`, `-7` or `3.14`? Texts such as `.5`, `3.` or `4-2` should be refused.

What must it remember? Not the digits, but only *what it's in the middle of*:

```text
             '-'              digit            '.'            digit
  ( start ) ─────→ ( sign ) ─────────→ (( int )) ─────→ ( dot ) ─────→ (( frac ))
      │                                 ▲   ↺ digit                        ↺ digit
      └─────────────── digit ───────────┘

   everything else  ───→  ( bad ), and from there never out again
```

The double brackets are the good states, the **accepting** ones: if the text ends *there*, the answer is yes. If it ends in *dot* (`3.`), it isn't finished, so no.

```c
#include <ctype.h>
#include <stdio.h>

enum State { START, SIGN, INT, DOT, FRAC, BAD };
const char *name[] = {"start", "sign", "int", "dot", "frac", "bad"};

enum State step(enum State s, char c) {
    int digit = isdigit((unsigned char)c);
    switch (s) {
    case START: return c == '-' ? SIGN : digit ? INT : BAD;
    case SIGN:  return digit ? INT : BAD;
    case INT:   return digit ? INT : c == '.' ? DOT : BAD;
    case DOT:   return digit ? FRAC : BAD;
    case FRAC:  return digit ? FRAC : BAD;
    default:    return BAD;
    }
}

int main(void) {
    const char *texts[] = {"-3.14", "42", "3.", ".5", "4-2"};
    for (int i = 0; i < 5; i++) {
        enum State s = START;
        printf("%-6s start", texts[i]);
        for (const char *p = texts[i]; *p; p++) { s = step(s, *p); printf("  '%c' %s", *p, name[s]); }
        printf("   %s\n", s == INT || s == FRAC ? "YES" : "no");
    }
}
```

```output
-3.14  start  '-' sign  '3' int  '.' dot  '1' frac  '4' frac   YES
42     start  '4' int  '2' int   YES
3.     start  '3' int  '.' dot   no
.5     start  '.' bad  '5' bad   no
4-2    start  '4' int  '-' bad  '2' bad   no
```

Follow the first line with your finger on the drawing. There's no more to it than that.

## Now the big words

What you've just built is a **finite automaton**. *Automaton* (plural **automata**) is the old word for a machine that runs by itself. *Finite*, because it has a fixed number of states. So:

> A **state machine** and a **finite automaton** are the same idea. Engineers say the first and mean orders, connections and buttons. Theorists say the second and mean machines that read text and answer yes or no.

**Automata theory** asks: which questions can such a machine answer at all, and which not? It's the beginning of the theory of what computers can do.

- **DFA**, *deterministic* finite automaton: for each state and letter, *exactly one* arrow. All of ours so far.
- **NFA**, *nondeterministic*: several arrows with the same letter are allowed. How can that work? See below.
- **Regular language**: a set of texts that such a machine can recognise, such as "all valid numbers".

And you know something from everyday life that's the same again: **regular expressions**. The machine above is `-?[0-9]+(\.[0-9]+)?`. A regex *is* a finite automaton, only written differently. When you run `grep`, it builds such a machine from your pattern and feeds the file through it.

## Several arrows at the same time

Does a text end in `ab`? This is the simplest drawing:

```text
   ↺ a, b
  ( 0 ) ──a──→ ( 1 ) ──b──→ (( 2 ))
```

In state 0, with an `a`, there are *two* possibilities: stay in 0 (it wasn't the end yet), or go to 1 (this could be the last `a`). The machine can't know which is right.

The trick: don't decide. **Put a finger on every state it could be in.**

```c
#include <stdio.h>

int main(void) {
    const char *text = "aabab";
    int on[3] = {1, 0, 0};                               /* a finger on 0 */
    for (const char *p = text; *p; p++) {
        int now[3] = {0};
        if (on[0]) { now[0] = 1; if (*p == 'a') now[1] = 1; }     /* two arrows for a */
        if (on[1] && *p == 'b') now[2] = 1;
        for (int i = 0; i < 3; i++) on[i] = now[i];               /* fingers without an arrow are lifted */
        printf("read %c: fingers on", *p);
        for (int i = 0; i < 3; i++) if (on[i]) printf(" %d", i);
        printf("%s\n", on[2] ? "   <- would be a yes" : "");
    }
}
```

```output
read a: fingers on 0 1
read a: fingers on 0 1
read b: fingers on 0 2   <- would be a yes
read a: fingers on 0 1
read b: fingers on 0 2   <- would be a yes
```

If at the end *one* finger is on a good state, the answer is yes. That's an NFA. It can't do more than a DFA (the *set of fingers* is itself a state again), but it's often much easier to draw.

## What it can't do

Are the brackets balanced in `((()))`? Try to draw it. After one opening bracket you need a state "one open", then "two open", "three open" …. For any depth, that's infinitely many circles. But the machine is *finite*.

**A finite automaton can't count without limit.** It has no paper to write on, only the state it's in. Therefore:

- "Valid number": this is possible.
- "Correctly nested brackets", HTML, the source text of a program: *not* possible. So a regular expression can't do it either.

Give the machine a stack in addition, and it can do brackets ([grammars](grammars.md)). Give it an endless tape to write on, and it can do *everything* a computer can: a **Turing machine** ([here](computability.md)). So this is a ladder:

```text
finite automaton     only its state               regex, protocols, buttons
   + stack           remembers nesting            brackets, programming languages
   + endless tape    remembers anything           every program
```

## How to design one

1. **List the events.** What can happen from outside?
2. **Find the states.** When does the same event have a different effect? Give them names that are *situations*: "waiting for payment", not "step 3".
3. **Draw** circles and arrows for the normal course.
4. **Make the table**, and fill in *every* field. This is where you find the mistakes: "what if the payment arrives after cancelling?"
5. **What's final?** What happens if nothing happens at all for a long time? (*Timeout* is an event too.)
6. Then write the code. It's almost only copying.

You need one if your code has several flags that must fit together, or if you hear the sentence "this must only be possible if …".

## Where you'll meet them

- **Network connections**: a TCP connection is `LISTEN`, `SYN-SENT`, `ESTABLISHED`, `CLOSE-WAIT` … exactly that, a published state machine.
- **Games**: enemy *patrols* → sees you → *chases* → near enough → *attacks*.
- **Lexers** in compilers, like our numbers ([how a language works](../languages/by-hand.md)).
- **`async`/`await`**: the compiler turns your function into a state machine that remembers at which `await` it stopped.
- **Chips**: a register for the state, gates for the table ([circuits](../machine/circuits.md)).
- **Checking designs**: a tool walks through *all* states and looks for bad ones ([formal verification](../frontiers/verification.md)).

## Jargon you can now read

| Term | Meaning |
|---|---|
| State | What you need to know about the past, always exactly one |
| Event, input, symbol | What happens; the letter that's read |
| Transition | Arrow: from here, with this, to there |
| Guard, action | Condition for a transition; what's done at it |
| FSM | Finite state machine |
| Automaton, automata | The same in theory; plural |
| DFA, NFA | Exactly one arrow per letter; several allowed |
| Accepting state | Ends here = yes |
| Dead / sink state | You never get out again |
| Statechart | State machine with states inside states |

## Exercises

On paper first.

1. A light switch with a button: each press goes from *off* to *dim* to *bright* to *off*. Draw it. How many states, how many events?
2. Extend the order by a **return**: possible only after delivery, with a refund. What do you change in the drawing, and what in the code?
3. A machine that says yes if a text has an *even* number of `a`. What must it remember?
4. Draw a door that can be open, closed or locked. Events: open, close, lock, unlock. Fill in the entire table.
5. Take a screen from your own project with several flags. Which combinations are nonsense? Draw it as a state machine.

<details><summary>Answers</summary>

1. Three states, *one* event ("press").
2. A state *returned* and an arrow from *delivered* with "return", action: refund. In the code, a new state, a new event, their names, and in `case DELIVERED` a line. Nothing else can break.
3. Only whether it's been even or odd so far. Two states; each `a` changes between them, and everything else stays. *Even* is the start and accepting (zero is even).
4. Twelve fields. Interesting ones: "lock" while open (refused, or does the bolt stick out?), "open" while locked (nothing happens).

</details>

## Going deeper

- "Introduction to state machines and statecharts" (statecharts.dev, stately.ai/docs): practical, with drawings that you can click.
- *Game Programming Patterns*, Robert Nystrom, chapter "State". Free online, funny, and very clear.
- *Introduction to the Theory of Computation*, Michael Sipser, chapter 1: the theoretical side.
