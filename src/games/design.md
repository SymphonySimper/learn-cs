# Game design for programmers

You can write a perfect engine, and nobody plays. This chapter is about the other half: why is something fun? There are no proofs, but there are useful ideas, and most of them also apply to other software.

## What is a game?

Sid Meier: "a series of interesting decisions". A decision is interesting if

- there is no obviously best choice,
- you know enough to choose sensibly, but not everything,
- the result counts.

"Sword with 10 damage or sword with 12 damage" is no decision. "Strong and slow, or weak and quick" is one.

## MDA

**Mechanics** (rules) → **dynamics** (what arises when playing) → **aesthetics** (what one feels). Designers build from left to right, and players experience from right to left. You only *control* the rules, but what counts is the feeling. So you cannot derive good games on paper. You have to build and try.

**Emergence**: few rules, much depth. Chess, Go, or fire that burns wood and wind that carries fire along (*Breath of the Wild*): rules that apply to *everything* bring about situations no one planned.

## The loop

```text
seconds:  aim, shoot, take cover
minutes:  clear a room, find ammunition
hours:    improve abilities, next region
```

If the innermost loop is no fun, the outer ones do not save it. So build *it* first, with grey blocks. A jump must already feel good in an empty room.

## Flow

If a game is too hard, it is frustrating. If it is too easy, it is boring. In between is a channel in which one forgets time (Csikszentmihalyi). It moves upwards, since the player gets better. The curve should be a *wave*: tension, relief, a little more tension.

Dynamic difficulty helps, as long as nobody notices. Offering a choice is more honest. Accessibility settings (slower, larger text, fewer simultaneous buttons) make games possible for more people and take nothing away from anyone.

## Teaching without text

Nintendo's pattern in four steps: *introduce* something in a safe place → *develop* it → a *twist* → *conclusion*. The first Goomba in *Super Mario Bros.* comes towards you slowly, with a block above for jumping. In five seconds you have learned three things, and read nothing.

## Feedback

Every action needs an answer, immediately, over several senses: sound, particles, short freezing, shaking, number. This is called **juice**. Compare "Juice it or lose it" (talk): the same Breakout, dead and alive.

## Balance

- **Intransitive**: rock–paper–scissors. No choice is always best.
- **Cost curve**: what may something with this strength cost?
- **Simulate**: let the computer play thousands of matches, and look for outliers:

```rust
#[derive(Clone, Copy)]
struct Unit { name: &'static str, health: f64, damage: f64, chance: f64, armour: f64 }

fn main() {
    let units = [Unit { name: "knight", health: 100., damage: 12., chance: 0.9, armour: 5. },
                 Unit { name: "archer", health: 60., damage: 22., chance: 0.7, armour: 0. },
                 Unit { name: "swarm", health: 80., damage: 5., chance: 3.0, armour: 0. }];   // three small hits
    let mut seed = 1u64;
    let mut random = || { seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; (seed >> 11) as f64 / (1u64 << 53) as f64 };
    print!("{:>8}", "");
    units.iter().for_each(|u| print!("{:>8}", u.name));
    println!();
    for a in units {
        print!("{:>8}", a.name);
        for b in units {
            let mut wins = 0;
            for round in 0..2000 {
                let (mut x, mut y) = (a, b);
                let mut turn = round % 2 == 0;                               // take turns in starting
                while x.health > 0. && y.health > 0. {
                    let (att, def) = if turn { (x, &mut y) } else { (y, &mut x) };
                    for _ in 0..att.chance.ceil() as u32 {
                        if random() < att.chance { def.health -= (att.damage - def.armour).max(1.); }
                    }
                    turn = !turn;
                }
                wins += (x.health > 0.) as u32;
            }
            print!("{:>7}%", wins / 20);
        }
        println!();
    }
}
```

```output
          knight  archer   swarm
  knight     50%     95%    100%
  archer      5%     50%     12%
   swarm      0%     88%     50%
```

Read each row: does somebody win against everyone? Then the others won't be played.

- **Positive feedback**: the player who is ahead gets stronger (Monopoly). Ends the game, frustrates early. **Negative**: the player who is behind gets help (blue shell).

## Economy

**Sources** and **sinks**. If more gold comes in than goes out, prices rise until it's worthless. Draw it as a flow, and simulate it like a queue.

## Testing

- **Watch, be silent.** Don't explain. You won't be sitting next to every player.
- After five people, you know the largest problems.
- What people *do* counts, not what they *suggest*. Problems they report are real, their solutions rarely are.
- Test early and often, even while it is still ugly.

## Finishing

Most games die not of bad ideas, but of being too large.

- Make something tiny first, and *finish* it: Pong, Snake, then an own idea in 48 hours (**game jam**).
- **Vertical slice**: a small piece with everything in it, rather than everything half.
- Your scope: estimate, halve it, and it will still take twice as long.
- **Kill your darlings.**

## Responsibility

Loot boxes, artificial waiting, daily streaks: techniques from gambling that work on children and on the vulnerable. "It brings in more" is not a sufficient reason. Ask yourself: would the player be *grateful* for this mechanism if they saw through it?

## Jargon you can now read

| Term | Meaning |
|---|---|
| Core loop | What you do all the time |
| MDA | Mechanics, dynamics, aesthetics |
| Emergent gameplay | Arises out of the rules |
| Juice | Exuberant feedback |
| Meta | What is currently considered the best way to play |
| Nerf, buff | Weaken, strengthen |
| Greybox | Level made of simple blocks |
| Vertical slice, MVP | Small finished piece; minimum |
| Retention, D1/D30 | Who comes back after 1 / 30 days |
| Dark pattern | Design against the user's interest |

## Exercises

1. Take a game you like. Write down the innermost loop, and three interesting decisions.
2. In the simulation, change *one* number so that no unit beats both of the others clearly.
3. Make a game in one weekend. A single mechanic. Show it to three people, and be silent.

## Going deeper

- *The Art of Game Design*, Jesse Schell.
- *A Theory of Fun*, Raph Koster.
- "Game Maker's Toolkit", Mark Brown (video series).
- "The Door Problem", Liz England: what everyone in a team thinks about, with one door as the example.
