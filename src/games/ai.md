# Game AI and pathfinding

Good game AI is not clever. It is *interesting*. An enemy who hits perfectly is no fun. The aim is to make it look clever and lose in an entertaining way.

## Finding a way: A*

You know Dijkstra from the algorithms part: spreads out evenly in all directions. **A\*** adds an estimate of what still lies ahead, the **heuristic** \\( h \\), and always takes the node with the smallest \\( f = g + h \\). If \\( h \\) never overestimates (straight-line distance), the path is guaranteed to be the shortest.

```rust
use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap};

type P = (i32, i32);

fn search(map: &[&[u8]], start: P, goal: P, weight: i32) -> Option<(Vec<P>, usize)> {
    let h = |p: P| ((p.0 - goal.0).abs() + (p.1 - goal.1).abs()) * weight;
    let mut open = BinaryHeap::from([(Reverse(h(start)), 0, start)]);
    let mut came: HashMap<P, (i32, P)> = HashMap::from([(start, (0, start))]);
    let mut visited = 0;
    while let Some((_, g, p)) = open.pop() {
        if g > came[&p].0 { continue; }                             // outdated entry
        visited += 1;
        if p == goal {
            let (mut path, mut at) = (vec![p], p);
            while at != start { at = came[&at].1; path.push(at); }
            return Some((path, visited));
        }
        for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)] {
            let q = (p.0 + dx, p.1 + dy);
            let Some(&tile) = map.get(q.1 as usize).and_then(|r| r.get(q.0 as usize)) else { continue };
            let cost = match tile { b'#' => continue, b'~' => 5, _ => 1 };   // swamp is slow
            if came.get(&q).is_none_or(|&(old, _)| g + cost < old) {
                came.insert(q, (g + cost, p));
                open.push((Reverse(g + cost + h(q)), g + cost, q));
            }
        }
    }
    None
}

fn main() {
    let map: Vec<&[u8]> = ["..............", ".....#........", ".....#..~~~...", ".....#..~~~...",
                           ".....#..~~~...", "..............", ".............."].iter().map(|r| r.as_bytes()).collect();
    let (start, goal) = ((1, 3), (12, 3));
    let (path, visited) = search(&map, start, goal, 1).unwrap();
    for (y, row) in map.iter().enumerate() {
        println!("{}", row.iter().enumerate().map(|(x, &c)|
            if path.contains(&(x as i32, y as i32)) { '*' } else { c as char }).collect::<String>());
    }
    println!("A* visited {visited}, Dijkstra {}", search(&map, start, goal, 0).unwrap().1);
}
```

```output
..............
.....#........
.....#..~~~...
.****#..~~~.*.
....*#..~~~.*.
....*********.
..............
A* visited 24, Dijkstra 80
```

In practice, games add a few things:

- **Navmesh** instead of a grid: walkable area as convex polygons. Fewer nodes, free movement within. Then the path is pulled tight like a string (**funnel algorithm**).
- **Hierarchical**: first rooms, then within the room.
- **Flow field**: if 1000 units have the *same* goal, run Dijkstra once *from the goal*, and store the direction for each cell.
- **Jump point search** on even grids: skip symmetrical paths.
- Distribute the calculation over several frames.

## Moving: steering

A path is not a movement. **Steering behaviours** (Craig Reynolds): desired velocity − current velocity = steering force. *Seek*, *flee*, *arrive* (brake in front of the goal), *wander*, *avoid*.

**Flocks (boids)**: only three rules for each bird: keep distance, fly in the same direction as your neighbours, stay with the group. No leader, no plan, and a flock emerges.

## Deciding

**State machine**: patrol → chase → attack → flee. This is clear and works well, up to about ten states. Then there are too many arrows to follow.

**Behaviour tree**: a tree that is walked through at each decision. **Sequence**: all in order, until one fails. **Selector**: try them in order until one succeeds. Standard in large games, since designers can plug it together.

```rust
#[derive(Debug, Clone, Copy, PartialEq)]
enum Status { Done, Failed, Running }
use Status::*;

enum Node {
    Sequence(Vec<Node>), Selector(Vec<Node>),
    Check(fn(&Guard) -> bool), Act(&'static str, fn(&mut Guard) -> Status),
}
struct Guard { health: i32, sees_player: bool, distance: i32 }

fn tick(node: &Node, g: &mut Guard, log: &mut Vec<&'static str>) -> Status {
    match node {
        Node::Check(f) => if f(g) { Done } else { Failed },
        Node::Act(name, f) => { log.push(name); f(g) }
        Node::Sequence(c) => c.iter().map(|n| tick(n, g, log)).find(|s| *s != Done).unwrap_or(Done),
        Node::Selector(c) => c.iter().map(|n| tick(n, g, log)).find(|s| *s != Failed).unwrap_or(Failed),
    }
}

fn main() {
    use Node::*;
    let brain = Selector(vec![
        Sequence(vec![Check(|g| g.health < 30), Act("flee", |g| { g.distance += 2; Running })]),
        Sequence(vec![Check(|g| g.sees_player),
            Selector(vec![Sequence(vec![Check(|g| g.distance <= 1), Act("attack", |g| { g.health -= 40; Done })]),
                          Act("approach", |g| { g.distance -= 1; Running })])]),
        Act("patrol", |_| Running),
    ]);
    let mut g = Guard { health: 100, sees_player: false, distance: 3 };
    for t in 0..8 {
        if t == 2 { g.sees_player = true; }
        let mut log = vec![];
        tick(&brain, &mut g, &mut log);
        println!("t={t} {:<9} distance {} health {}", log.join(","), g.distance, g.health);
    }
}
```

```output
t=0 patrol    distance 3 health 100
t=1 patrol    distance 3 health 100
t=2 approach  distance 2 health 100
t=3 approach  distance 1 health 100
t=4 attack    distance 1 health 60
t=5 attack    distance 1 health 20
t=6 flee      distance 3 health 20
t=7 flee      distance 5 health 20
```

**Utility AI**: each action gets points from curves ("hunger × nearness of food"), and the highest wins. Smooth and lively; The Sims.

**GOAP / planners**: describe actions with preconditions and effects, and let A* search for the sequence to the goal. Surprising solutions, harder to control.

## Perception

Enemies must not know everything. Field of view + raycast, hearing with a radius, memory ("last seen here"), and a *reaction time* of 200–400 ms. Without it they seem like machines. If they *say* what they are thinking ("He must be over there!"), they appear twice as intelligent.

## Opponents for board games

**Minimax** with **alpha–beta** pruning: the best move, supposing the opponent also plays the best. **Monte Carlo tree search**: play many random games from promising positions. AlphaGo joined this with neural networks. See the AI part.

## Machine learning in games

Rarely for opponents: difficult to steer, expensive to train, and the designer cannot say "make it a bit braver". Often for testing (bots that find holes), animation, and graphics.

## Fairness

- **Tokens**: only two of ten enemies may attack at the same time. The others circle and threaten.
- The first shot misses on purpose.
- **Rubber band** in racing games: drivers who are behind get faster. Use it carefully: players notice.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Heuristic, admissible | Estimate; one that never overestimates |
| Navmesh, navgrid | Walkable area |
| Flow field | Direction for each cell |
| Steering, boids | Forces for movement; flock |
| FSM, BT, GOAP, utility AI | Four kinds of decision-making |
| Blackboard | Shared notes of the agents |
| Aggro | Whom the enemy goes for |
| Barks | Short exclamations by figures |

## Exercises

1. In the A* program, set the weight to 5. What happens to the path and the number visited?
2. Which heuristic is right if diagonal steps are allowed (cost 1.4)?
3. Program the three boid rules for 30 points.

<details><summary>Answers</summary>

1. Fewer visited, but the path is no longer guaranteed to be the shortest (**weighted A\***). It may cost at most five times as much.
2. **Octile**: `max(dx, dy) + 0.4 * min(dx, dy)`.

</details>

## Going deeper

- redblobgames.com, "Introduction to A*". The best explanation there is.
- *Programming Game AI by Example*, Mat Buckland. Game AI Pro (free online).
- "Building the AI of F.E.A.R. with Goal Oriented Action Planning", Jeff Orkin.
