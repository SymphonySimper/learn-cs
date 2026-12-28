# Entities, components and data-oriented design

A game has players, enemies, doors, bullets, trees. They share abilities in every combination. How do you organise that? The history of the answers is a history of software design in small.

## Inheritance, and why it fails

`Entity → Character → Enemy → FlyingEnemy`. Then comes a flying enemy that you can ride, and a door that is hostile. A tree of classes allows only *one* division, and games have many. The common base class grows until it can do everything.

## Components

**Composition**: an entity is only a number. Properties are data attached to it: `Position`, `Velocity`, `Health`, `Sprite`. What it *is* follows from what it *has*. A door with `Health` can be destroyed. Nobody had to write a class for this.

Unity and Godot do it like this, with objects as containers.

## ECS

**Entity–component–system** goes further:

- **Entity**: only an ID.
- **Component**: only data, no behaviour.
- **System**: a function over *all* entities that have certain components.

```rust
use std::collections::BTreeMap;

type Id = usize;
#[derive(Default)]
struct World {
    next: Id,
    position: BTreeMap<Id, (f32, f32)>,
    velocity: BTreeMap<Id, (f32, f32)>,
    health: BTreeMap<Id, i32>,
    burning: BTreeMap<Id, u32>,                  // for how many more ticks
}

impl World {
    fn spawn(&mut self) -> Id { self.next += 1; self.next }
    fn despawn(&mut self, id: Id) {
        self.position.remove(&id); self.velocity.remove(&id); self.health.remove(&id); self.burning.remove(&id);
    }
}

fn movement(w: &mut World) {                     // everything with position AND velocity
    for (id, v) in &w.velocity {
        if let Some(p) = w.position.get_mut(id) { p.0 += v.0; p.1 += v.1; }
    }
}
fn fire(w: &mut World) {                         // everything that burns and can be hurt
    for (id, ticks) in &mut w.burning {
        if let Some(h) = w.health.get_mut(id) { *h -= 10; }
        *ticks -= 1;
    }
    w.burning.retain(|_, t| *t > 0);
}
fn death(w: &mut World) {
    let dead: Vec<Id> = w.health.iter().filter(|(_, h)| **h <= 0).map(|(id, _)| *id).collect();
    for id in dead { println!("  {id} is gone"); w.despawn(id); }
}

fn main() {
    let mut w = World::default();
    let bird = w.spawn(); w.position.insert(bird, (0., 5.)); w.velocity.insert(bird, (1., 0.)); w.health.insert(bird, 100);
    let door = w.spawn(); w.position.insert(door, (3., 0.)); w.health.insert(door, 25);
    let cloud = w.spawn(); w.position.insert(cloud, (9., 9.)); w.velocity.insert(cloud, (0.1, 0.));
    w.burning.insert(bird, 2); w.burning.insert(door, 5); w.burning.insert(cloud, 5);   // burns, unharmed
    for tick in 1..=4 {
        println!("tick {tick}");
        movement(&mut w); fire(&mut w); death(&mut w);
    }
    println!("bird {:?} at {:?}, {} left", w.health[&bird], w.position[&bird], w.position.len());
}
```

```output
tick 1
tick 2
tick 3
  2 is gone
tick 4
bird 80 at (4.0, 5.0), 2 left
```

A new effect = a new component + a new system. Existing code remains untouched.

## Why it is fast

Here comes the machine part again. Fetching from memory costs 100 ns, and 200 instructions in the meantime. Objects scattered over memory, with everything in them, mean: a wait at each access.

**Data-oriented design**: arrange data the way it is *used*. The movement system reads only positions and velocities. If they stand tightly in arrays, 5–10 of them come with each cache line, the prefetcher helps, and SIMD works.

- **AoS**, array of structures: `[{x,y,health,name}, …]`.
- **SoA**, structure of arrays: `{x: […], y: […], health: […]}`.

```rust
use std::time::Instant;
#[derive(Clone)]
#[allow(dead_code)]
struct Object { x: f32, v: f32, other: [f32; 30] }              // 128 bytes, like a real game object

fn main() {
    let n = 1_000_000;
    let mut objects = vec![Object { x: 0.0, v: 1.0, other: [0.0; 30] }; n];
    let (mut xs, vs) = (vec![0.0f32; n], vec![1.0f32; n]);
    let time = |f: &mut dyn FnMut()| { let t = Instant::now(); for _ in 0..20 { f() } t.elapsed().as_secs_f64() * 50.0 };
    let aos = time(&mut || for o in &mut objects { o.x += o.v * 0.016; });
    let soa = time(&mut || for (x, v) in xs.iter_mut().zip(&vs) { *x += v * 0.016; });
    println!("objects {aos:.2} ms, arrays {soa:.2} ms, factor {:.0}", aos / soa);
    assert!((objects[7].x - xs[7]).abs() < 1e-6);
}
```

```text,sample
objects 7.49 ms, arrays 0.29 ms, factor 26
```

Real ECSs (Bevy, flecs, EnTT) store entities with the *same set* of components together in tables (**archetypes**), or each component tightly packed with an index table (**sparse set**). The first iterates faster, and the second adds and removes faster.

Moreover: if a system declares what it reads and writes, the engine can run systems that don't interfere **in parallel** automatically.

## Stable references

An entity dies, and its number is given out again. An old reference suddenly points to somebody else. The solution is a **generation**: ID = (index, generation), and the generation rises with each reuse. Old references are recognised as invalid. Useful far beyond games.

## When not

100 objects and complicated rules? Then ordinary structs with `Vec`s are easier. In a UI, or a turn-based game, an ECS is a detour. It pays off with many similar things and with many combinations.

## Other patterns

- **Command**: an action is stored as an object. Gives undo, replay, networking.
- **Event queue**: "enemy died" → sound, points, achievement, without the parts knowing each other.
- **State machine** for behaviour and menus; **pushdown** (a stack) for "pause over inventory over game".
- **Object pool**: reuse bullets instead of allocating.
- **Spatial partition**: described in the geometry chapter.
- **Data-driven**: values in files, not in code. Designers change them while the game is running (**hot reload**).

**Scripting** (Lua, C#, GDScript, Wasm) for rules, a fast language for the engine.

## What an engine contains

Window and input, renderer, physics, sound, animation, **asset pipeline** (convert raw files into quick-loading ones), scenes, scripts, UI, network, *editor*. The editor is often the largest part.

**Take**: Godot (free, open), Unity, Unreal, Bevy (Rust). Write a *game*, not an engine, if you want a game.

## Jargon you can now read

| Term | Meaning |
|---|---|
| ECS | Entities, components, systems |
| Archetype, sparse set | Two ways of storing |
| AoS, SoA | Array of structures, structure of arrays |
| Data-oriented design | Arranging by use |
| Generational index | ID with a counter against stale references |
| Hot / cold data | Often / seldom needed |
| Prefab | Template for entities |
| Scene graph | Tree of parents and children |
| Asset pipeline | From raw file to game file |

## Exercises

1. Add poison that spreads to neighbours. Which components, which systems?
2. Write `Pool<T>` with a generational index.
3. In what order must movement, collision, damage, death, drawing run? What happens if you swap two?

<details><summary>Answers</summary>

2. `slots: Vec<(u32, Option<T>)>`, `free: Vec<usize>`. `get(id)` compares the generation; `remove` raises it.
3. As listed. Drawing before moving: one frame of delay. Death before damage: the dead act for another tick.

</details>

## Going deeper

- *Game Programming Patterns*, "Component", "Data Locality".
- "Data-Oriented Design and C++", Mike Acton (talk).
- *Game Engine Architecture*, Jason Gregory.
- "Using Rust For Game Development", Catherine West (talk): the way to generational indices.
