# BFS and DFS, step by step

**Breadth-first search** and **depth-first search** are two ways to walk through things that are connected: rooms, friends, web pages, moves in a game. Learn these two slowly, and half of all graph problems become the same problem.

## The picture

Six rooms and the doors between them:

```text
    A ─── B ─── D
    │     │     │
    C ─── E ─── F
```

This is a **graph**: rooms are **nodes**, doors are **edges**. In a program you write down for each node whom it's connected to. This is the **adjacency list**:

```text
A: B C       B: A D E     C: A E
D: B F       E: B C F     F: D E
```

You stand in A and want to visit every room once.

## Breadth first: the ripple

Drop a stone into the water at A. The wave reaches first the rooms one door away, then those two doors away, and so on.

To do this, keep a **queue**, like at a till: join at the back, be served from the front. And a list of who has been **seen**, or you'll walk in circles.

```text
take   its new neighbours   queue afterwards
                            A
A      B, C                 B C
B      D, E  (A is seen)    C D E
C      none  (A, E seen)    D E
D      F                    E F
E      none                 F
F      none                 empty: done
```

The order is A B C D E F. Distances: B and C 1, D and E 2, F 3. **BFS finds the shortest way**, counted in doors, because it finishes everything near before it touches anything farther.

## Depth first: the maze

The other way: go on as long as you can. In a dead end, go back to the last room with an untried door.

```text
A → B → D → F → E → C    (from C: A and E are seen, dead end, all the way back)
```

The order is A B D F E C. There's no shortest way here. C is right beside A, and we reached it last. In return, DFS needs only a few lines, since the *call stack* remembers the way back.

Here are both in one program:

```c
#include <stdio.h>
#include <string.h>

enum { N = 6 };
const char *name = "ABCDEF";
int door[N][N];                                  /* door[a][b] = 1: there is one */
int seen[N];

void connect(char a, char b) { door[a - 'A'][b - 'A'] = door[b - 'A'][a - 'A'] = 1; }

void bfs(int start) {
    int queue[N], head = 0, tail = 0, distance[N] = {0};
    seen[start] = 1;
    queue[tail++] = start;
    while (head < tail) {                        /* somebody is still waiting */
        int room = queue[head++];                /* from the FRONT */
        printf("%c(%d) ", name[room], distance[room]);
        for (int next = 0; next < N; next++)
            if (door[room][next] && !seen[next]) {
                seen[next] = 1;                  /* mark when joining, not when served */
                distance[next] = distance[room] + 1;
                queue[tail++] = next;
            }
    }
    printf("\n");
}

void dfs(int room) {
    seen[room] = 1;
    printf("%c ", name[room]);
    for (int next = 0; next < N; next++)
        if (door[room][next] && !seen[next]) dfs(next);
}

int main(void) {
    connect('A', 'B'); connect('A', 'C'); connect('B', 'D'); connect('B', 'E');
    connect('C', 'E'); connect('D', 'F'); connect('E', 'F');
    printf("BFS: "); bfs(0);
    memset(seen, 0, sizeof seen);
    printf("DFS: "); dfs(0); printf("\n");
}
```

```output
BFS: A(0) B(1) C(1) D(2) E(2) F(3) 
DFS: A B D F E C
```

Compare them: the only real difference is *which waiting room comes next*. The oldest (queue) → BFS. The newest (stack) → DFS.

## Which one?

| The question says | Take |
|---|---|
| fewest steps, shortest way (all steps equal) | BFS |
| can I get there at all? | either |
| how many groups, how large is each? | either, DFS is shorter |
| all ways, all combinations | DFS (**backtracking**) |
| is there a circle? in which order? | DFS |
| steps cost different amounts | neither: Dijkstra ([next chapter](graphs.md)) |

## A classic: counting islands

Here is a map of water `.` and land `#`. How many islands are there? Land that touches up, down, left or right belongs together.

Where's the graph? *Each piece of land is a node, and neighbours are connected.* You needn't build it; you can calculate the neighbours.

The plan: go through all cells. If you find land that's still unseen, it's a **new island**. Count one, and let DFS sink the whole island, so it isn't counted again.

```c
#include <stdio.h>

enum { H = 5, W = 8 };
char map[H][W + 1] = {
    "##...#..",
    "#...###.",
    "..#..#..",
    ".##....#",
    "......##",
};

int sink(int y, int x) {                                   /* returns the size */
    if (y < 0 || x < 0 || y >= H || x >= W) return 0;      /* off the map */
    if (map[y][x] != '#') return 0;                        /* water, or already sunk */
    map[y][x] = '.';                                       /* this is our "seen" */
    return 1 + sink(y - 1, x) + sink(y + 1, x) + sink(y, x - 1) + sink(y, x + 1);
}

int main(void) {
    int islands = 0;
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++)
            if (map[y][x] == '#') printf("island %d has size %d\n", ++islands, sink(y, x));
}
```

```output
island 1 has size 3
island 2 has size 5
island 3 has size 3
island 4 has size 3
```

Look at `sink` again. It checks *itself* whether it may be here. This is simpler than checking before each of the four calls, and works for nearly every problem on a grid.

The same program solves "largest island", "fill with colour", "how many groups of friends" and "which computers can reach each other".

## The four usual mistakes

1. **`seen` forgotten**: it runs for ever, or until the stack overflows.
2. **Marked too late** (when taking out instead of when putting in): the same room stands in the queue many times.
3. **DFS for the shortest way.** It finds *a* way.
4. **Started only once**, although the graph has several separate parts. That is why we loop over all nodes, as with the islands.

## What it costs

Each node is visited once, and each edge looked at once or twice: **O(V + E)** (V for nodes, *vertices*; E for edges). For a grid, that's the number of cells. (Our program with the table `door` looks at all N² pairs. With real lists it's V + E.)

## Jargon you can now read

| Term | Meaning |
|---|---|
| BFS, DFS | In rings, with a queue; into the depth, with a stack |
| Node (vertex), edge | Thing; connection |
| Adjacency list | For each node, its neighbours |
| Visited, seen | The marks against walking in circles |
| Level | All nodes at the same distance |
| Flood fill | Reaching everything connected from one point |
| Connected component | A group that hangs together |

## Exercises

1. On paper: do both searches beginning at F. Write down the queue at each step. Take neighbours in alphabetical order.
2. Change the island program so that diagonal neighbours count too.
3. In the first program, remember for each room from where you entered it, and print the way from A to F.
4. Solve the 3 × 3 maze: write the map yourself, with start and goal. What do you change to get the *fewest* steps?

<details><summary>Answers</summary>

1. BFS: F D E B C A. (F: D, E; D: B; E: C; B: A.) DFS: F D B A C E.
2. Eight calls instead of four. Two loops over −1, 0, 1 are shorter.
3. An array `from`; when joining, `from[next] = room`. Then walk back from F to A, and print it the other way round.
4. A queue of cells instead of recursion, and a distance per cell. The complete program is in the next chapter.

</details>

## Going deeper

- visualgo.net/en/dfsbfs: watch both.
- redblobgames.com/pathfinding/a-star/introduction.html: from BFS to A\*, interactive.
