# Procedural generation

Instead of building a world by hand, write a program that builds worlds. *Rogue* (1980) needed this for want of memory. *Minecraft* and *No Man's Sky* made endless worlds of it. The art is not in chance but in the **rules** that tame chance.

## Principles

- **Seed**: the same number, the same world. Saves space, and makes errors repeatable.
- **Local**: calculate each place from its coordinates only, `hash(seed, x, y)`. Then you can generate any part at any time in any order.
- **Check and repair**: generate, test (is the exit reachable?), throw away or mend.
- **Ten thousand bowls of oatmeal** (Kate Compton): each is unique, and nobody cares. Being different is not the same as being *noticeably* different.

## Terrain

**Noise** in several octaves (from the shader chapter) as height. Then improve it: a power for flat valleys and steep peaks, *ridged* noise for ridges, **erosion** (let drops of water run down and carry earth along) for natural valleys. Two further noises for temperature and rainfall give the **biome**.

## Caves: cellular automata

Start by filling 45% of the cells with rock at random. Then several times: a cell becomes rock if at least 5 of the 9 cells around it (including itself) are rock.

```rust
use std::collections::{HashSet, VecDeque};
const W: i32 = 60;
const H: i32 = 16;

fn main() {
    let mut seed = 2026u32;
    let mut chance = |p: u32| { seed ^= seed << 13; seed ^= seed >> 17; seed ^= seed << 5; seed % 100 < p };
    let mut rock: HashSet<(i32, i32)> = HashSet::new();
    for y in 0..H { for x in 0..W { if chance(45) { rock.insert((x, y)); } } }

    let is_rock = |r: &HashSet<(i32, i32)>, x: i32, y: i32| !(0..W).contains(&x) || !(0..H).contains(&y) || r.contains(&(x, y));
    for _ in 0..4 {
        rock = (0..H).flat_map(|y| (0..W).map(move |x| (x, y))).filter(|&(x, y)| {
            (-1..=1).flat_map(|dy| (-1..=1).map(move |dx| (dx, dy))).filter(|(dx, dy)| is_rock(&rock, x + dx, y + dy)).count() >= 5
        }).collect();
    }

    // Check and repair: keep only the largest cave that hangs together.
    let mut seen = HashSet::new();
    let mut best: Vec<(i32, i32)> = vec![];
    for y in 0..H { for x in 0..W {
        if is_rock(&rock, x, y) || !seen.insert((x, y)) { continue; }
        let (mut cave, mut queue) = (vec![], VecDeque::from([(x, y)]));
        while let Some((x, y)) = queue.pop_front() {
            cave.push((x, y));
            for q in [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)] {
                if !is_rock(&rock, q.0, q.1) && seen.insert(q) { queue.push_back(q); }
            }
        }
        if cave.len() > best.len() { best = cave; }
    } }
    let open: HashSet<_> = best.iter().copied().collect();
    for y in 0..H { println!("{}", (0..W).map(|x| if open.contains(&(x, y)) { '.' } else { '#' }).collect::<String>()); }
    println!("{} open cells, all reachable", open.len());
}
```

```output
#########..###############....##############################
##..........#######............#############################
#............#####.............#############################
.........#...####.............##############################
........###..###..............##############################
#........#....##..............##############################
###............##..............#############################
####...........###..............############################
####............#................###########################
#####............................###########################
######............................##########################
######...................###.......#########################
######..................#####......#########################
######............##....#####......#########################
######.....###...####..#######....##########################
#######...##################################################
352 open cells, all reachable
```

Four rounds of a rule of one line, and it looks like a cave.

## Dungeons

- **BSP**: divide the rectangle again and again, put a room into each part, connect siblings. Tidy.
- **Rooms and corridors**: throw rooms down at random, refuse those that overlap; Delaunay + minimum spanning tree for the corridors, and then a few additional edges so that there are circles.
- **Random walk**: a drunken miner digs.
- **Handmade pieces**, put together by chance (*Spelunky*): often the best. People design the small pieces, and chance makes the whole surprising.

**Locks and keys**: generate first a graph of the *course* (the key must lie before the door), then the space for it.

## Wave function collapse

Given: tiles with rules about which may lie next to each other. Each cell begins with *all* possibilities. Take the one with the fewest left, decide by chance, and pass the consequences on to the neighbours. It is constraint solving as in Sudoku. In case of a contradiction: go back, or begin again.

```rust
/// Tiles: sea, beach, grass, wood. Neighbours may differ by at most one step.
const TILES: [char; 4] = ['~', '.', '"', 'T'];
const W: usize = 48;
const H: usize = 9;

fn main() {
    let mut seed = 11u32;
    let mut random = |n: usize| { seed = seed.wrapping_mul(1103515245).wrapping_add(12345); (seed >> 16) as usize % n };
    let mut cell = vec![0b1111u8; W * H];                               // one bit for each possible tile
    let around = |i: usize| {
        let (x, y) = (i % W, i / W);
        [(x > 0).then(|| i - 1), (x + 1 < W).then(|| i + 1), (y > 0).then(|| i - W), (y + 1 < H).then(|| i + W)]
            .into_iter().flatten()
    };
    loop {
        let fewest = cell.iter().map(|c| c.count_ones()).filter(|&n| n > 1).min();
        let Some(fewest) = fewest else { break };
        let candidates: Vec<usize> = (0..W * H).filter(|&i| cell[i].count_ones() == fewest).collect();
        let i = candidates[random(candidates.len())];
        let options: Vec<u8> = (0..4).filter(|t| cell[i] >> t & 1 == 1).collect();
        cell[i] = 1 << options[random(options.len())];
        let mut stack = vec![i];
        while let Some(i) = stack.pop() {                                // pass on the consequences
            let allowed = (cell[i] | cell[i] << 1 | cell[i] >> 1) & 0b1111;
            for n in around(i) {
                let left = cell[n] & allowed;
                if left != cell[n] { cell[n] = left; stack.push(n); }
            }
        }
    }
    assert!(cell.iter().all(|c| c.count_ones() == 1));
    for row in cell.chunks(W) { println!("{}", row.iter().map(|c| TILES[c.trailing_zeros() as usize]).collect::<String>()); }
}
```

```output
~~~...".~.~...~~.""".~."."TTT".""T"".""""T".~~~~
.~~~~~....~~~...~....~..."T"".."T".".""T"".~~..~
..~..~..~~~.~~~~."..~..~~."".."""...~..""".~..".
~~...~~~~~~...~~...~~.~~~."..."".~.~~~."..~.~.""
.~~.~~.~~~~~~..~~~.~~~.~."".~.".~~.~~.""..~~.~..
..~~~.~~....~~..~..~~......~~~..~..~.~...~~~~...
""..~~~..~.".~~~.~.~.~~~.~.~~..~..~~~....~....~~
""""..~....".~~~~...~~..~~..~~~~~~~.~~~~~~."""..
".".~..".".".~~.~~...~...~..~~~~......~~.~."""""
```

## Grammars

Replacement rules, as in the theory part. **L-systems** for plants: `F → F[+F]F[-F]F`, replaced a few times and drawn as movements of a pen, gives a bush. **Shape grammars** for houses: façade → floors → windows. For texts: `"{hero} looks for {thing} in {place}"`.

## Things, quests, names

- **Loot**: base type + rarity + random properties with a budget.
- **Names**: a Markov chain over the letters of a list of real names.
- **Stories**: *simulate* a world, and let the player discover it (*Dwarf Fortress*).

## Infinite worlds

Divide into **chunks**, generate those near the player, forget those far away, and only save *changes*. Structures that reach beyond a chunk (a village): each chunk asks deterministically whether one *begins* in the neighbourhood.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Procgen, PCG | Procedural content generation |
| Octaves, lacunarity, gain | Layers of noise; ratio of frequencies; of strengths |
| Biome | Region by climate |
| BSP | Binary space partition |
| WFC | Wave function collapse |
| L-system | Replacement system for plants |
| Chunk, streaming | Piece of world; loading and discarding |
| Roguelike | Random levels, permanent death |

## Exercises

1. In the caves, change 45 to 40 and to 50. What happens?
2. In a generated maze, how do you make sure the exit is as far away as possible?
3. Draw an L-system with a turtle (SVG lines suffice).

<details><summary>Answers</summary>

1. Large open spaces; tiny separate holes. There is a sharp transition between them (percolation).
2. BFS from the start; the exit goes to the cell with the greatest distance.

</details>

## Going deeper

- *Procedural Content Generation in Games*, Shaker, Togelius and Nelson. Free online.
- "So you want to build a generator…", Kate Compton.
- *Spelunky*, Derek Yu (book), and the interactive explanation of its generator by Darius Kazemi.
