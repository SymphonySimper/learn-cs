# The game loop and input

A game is a program that never waits. Whether you press a key or not: sixty times a second, a new picture appears. This rhythm, the **game loop**, is the skeleton of every game.

```text
loop:
    read input
    move the world on (fixed steps)
    draw (as often as possible)
```

At 60 pictures per second, you have 16.7 ms for everything. At 120 pictures per second, you have 8.3 ms. If you are late *once*, players see it.

## A complete game

All the parts at a small scale. The input here is a prepared text, so that it can run without a keyboard, which also shows a useful property: a game whose input can be recorded can be tested.

```rust
use std::collections::VecDeque;

const W: i32 = 16;
const H: i32 = 6;

#[derive(Clone, Copy, PartialEq)]
enum Dir { Up, Down, Left, Right }

struct Game { snake: VecDeque<(i32, i32)>, dir: Dir, food: (i32, i32), seed: u32, over: bool }

impl Game {
    fn new() -> Self {
        Game { snake: VecDeque::from([(4, 2), (3, 2), (2, 2)]), dir: Dir::Right, food: (8, 2), seed: 9, over: false }
    }

    fn input(&mut self, key: char) {
        let wanted = match key { 'w' => Dir::Up, 's' => Dir::Down, 'a' => Dir::Left, 'd' => Dir::Right, _ => return };
        let opposite = matches!((self.dir, wanted), (Dir::Up, Dir::Down) | (Dir::Down, Dir::Up)
                                                  | (Dir::Left, Dir::Right) | (Dir::Right, Dir::Left));
        if !opposite { self.dir = wanted; }
    }

    fn update(&mut self) {                                   // knows nothing of keys or screens
        if self.over { return; }
        let (x, y) = self.snake[0];
        let head = match self.dir {
            Dir::Up => (x, y - 1), Dir::Down => (x, y + 1), Dir::Left => (x - 1, y), Dir::Right => (x + 1, y),
        };
        let outside = !(0..W).contains(&head.0) || !(0..H).contains(&head.1);
        if outside || self.snake.contains(&head) { self.over = true; return; }
        self.snake.push_front(head);
        if head == self.food {
            while self.snake.contains(&self.food) {
                self.seed = self.seed.wrapping_mul(1103515245).wrapping_add(12345);
                self.food = ((self.seed >> 16) as i32 % W, (self.seed >> 20) as i32 % H);
            }
        } else { self.snake.pop_back(); }
    }

    fn draw(&self) {                                         // reads the world, never changes it
        for y in 0..H {
            println!("|{}|", (0..W).map(|x| match (x, y) {
                p if p == self.snake[0] => '@',
                p if self.snake.contains(&p) => 'o',
                p if p == self.food => '*',
                _ => ' ',
            }).collect::<String>());
        }
        println!("length {}{}", self.snake.len(), if self.over { ", game over" } else { "" });
    }
}

fn main() {
    let mut game = Game::new();
    for (step, key) in "....s.a...w.......".chars().enumerate() {
        game.input(key);
        game.update();
        if step == 3 || step == 9 { game.draw(); }
    }
    game.draw();
}
```

```output
|                |
|        *       |
|     ooo@       |
|                |
|                |
|                |
length 4
|                |
|        *       |
|                |
|                |
|    @ooo        |
|                |
length 4
|    @           |
|    o   *       |
|    o           |
|    o           |
|                |
|                |
length 4, game over
```

`update` and `draw` are strictly separate. So you can simulate without drawing (server, tests, replays), and draw without simulating (pause).

## Input

Three questions you can ask a key:

- **held**: the button is down now. Use it for running.
- **just pressed**: jumping.
- **just released**: letting go of the bow.

For this you need the state of the previous frame. Collect events and process them at the beginning of a *simulation step*, otherwise short presses get lost.

**Actions rather than keys**: the code asks for `Jump` and not for `Space`. A table maps between them. Then controllers and own key assignments work by themselves, and accessibility improves.

**Dead zone**: sticks are never exactly at 0. So ignore the inner 15%, and stretch the rest to the full range.

## Feel

What separates "works" from "feels good" is often a matter of a few milliseconds of generosity:

- **Coyote time**: jumping is still allowed 100 ms after leaving the edge.
- **Jump buffer**: the player pressed jump 100 ms *before* landing. Remember it, and jump on landing.
- **Variable height**: let go early, jump lower.
- **Response at once**: animation, sound, even if the effect comes later.

The player never notices these aids. They only say: "the controls are good".

## Latency

From the press of a button to light on the screen: controller (4 ms) + waiting for the next frame (0–16) + simulation + drawing (16) + GPU queue (16) + screen (5–20). This quickly adds up to 60–100 ms. Below about 50 ms it feels direct. It gets better with: higher frame rate, reading input as late as possible, a short queue.

## Time

- **Fixed** steps for the simulation (from the physics part), with interpolation when drawing.
- **Game time ≠ real time**: slow motion is `dt * 0.3`, pause is 0. The menu goes on running in real time.
- **Hit stop**: freeze the picture for 50 ms when a hit lands. It gives blows weight.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Tick, frame | Simulation step; picture |
| Frame budget, frame pacing | Time per picture; evenness |
| Delta time | Time since the last step |
| Dead zone | Ignored centre of the stick |
| Input buffering, coyote time | Remembering presses; edge tolerance |
| Input lag | From the press to the picture |
| Game feel, juice | How it feels; the effects for it |
| Headless | Without a picture |

## Exercises

1. The snake dies if you press `w` and then `a` very quickly within one step while going right. Why, and what helps?
2. Build it with `macroquad` or `crossterm`, with a real keyboard.
3. Write a platform game with one figure and one platform. Then add coyote time and compare.

<details><summary>Answers</summary>

1. Right → up is allowed, up → left as well, but before a step has happened. The snake turns by 180°. Compare with the direction of the last *step*, or put inputs into a queue and take one per step.

</details>

## Going deeper

- *Game Programming Patterns*, Robert Nystrom. Free online, excellent, also beyond games.
- "Scroll Back: The Theory and Practice of Cameras in Side-Scrollers", Itay Keren.
- "Celeste & Forgiveness", Maddy Thorson.
