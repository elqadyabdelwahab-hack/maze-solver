# Maze Solver: BFS, DFS, UCS, A* and a Genetic Algorithm

A Python maze solver that runs five different algorithms on the same maze and compares them
on path length, cost, number of expanded cells and running time. It ships with a desktop
interface (tkinter) that draws the maze, shows every cell each search expanded, and displays
the full comparison table next to it.

The project was written for the Artificial Intelligence course project. It uses only the
Python standard library, so there is nothing to install.

## Algorithms implemented

| Algorithm | Type | Optimal? | Main data structure |
|---|---|---|---|
| BFS (Breadth-First Search) | Uninformed | Yes, for equal step costs | Queue (`collections.deque`) |
| DFS (Depth-First Search) | Uninformed | No | Stack (a list) |
| UCS (Uniform Cost Search) | Uninformed | Yes, always | Priority queue (`heapq`) |
| A* Search | Informed (Manhattan heuristic) | Yes, the heuristic is admissible | Priority queue (`heapq`) |
| Genetic Algorithm | Evolutionary, population based | No guarantee, but reaches the optimum on these mazes | Population of candidate paths |

## How to run

```bash
# comparison table of the five algorithms in the terminal
python main.py

# the desktop interface
python main.py --gui

# self check: every algorithm on every built-in maze
python main.py --verify

# a single algorithm
python main.py --algo A*
```

## Project structure

```
maze_solver_project/
├── main.py        entry point, runs the five algorithms and prints the comparison table
├── maze.py        maze loading, neighbours, Manhattan distance, path rebuilding
├── result.py      the shared SearchResult object every algorithm returns
├── bfs.py         breadth-first search
├── dfs.py         depth-first search
├── ucs.py         uniform cost search
├── a_star.py      A* search with the Manhattan heuristic
├── ga.py          genetic algorithm (population, crossover, mutation)
├── gui.py         tkinter interface with the animated search and the comparison panel
└── docs/          Arabic documentation (README_AR.pdf) and screenshots
```

Each algorithm lives in its own file and exposes the same `solve(maze)` function, so they can
be swapped and compared without touching the rest of the code.

## Results

Same 31 x 31 maze, same start and goal, from `python main.py`:

| Algorithm | Path found | Path length | Cost | Cells expanded | Time |
|---|---|---|---|---|---|
| BFS | yes | 57 | 56 | 419 | 0.8 ms |
| DFS | yes | 125 | 124 | 423 | 0.8 ms |
| UCS | yes | 57 | 56 | 419 | 1.0 ms |
| A* | yes | 57 | 56 | 132 | 0.4 ms |
| GA | yes | 57 | 56 | 9600 | 514.7 ms |

Length is the number of cells in the path, start and goal included. Cost is the sum of the
step costs, which equals the length minus one. Expanded is the number of states taken out of
the frontier. Time is the time spent inside the algorithm.

What the numbers show:

- BFS, UCS, A* and the genetic algorithm all return the shortest path. DFS returns a valid but
  much longer one.
- A* expands 132 cells where BFS and UCS expand 419, because the Manhattan heuristic pulls the
  search towards the goal. With equal step costs UCS behaves exactly like BFS.
- The genetic algorithm reaches the same optimal path but scores 9,600 individuals and takes
  about half a second, against under a millisecond for the four search algorithms.

## Requirements

Python 3.8 or newer. No third-party packages.

## Authors

Abdelwahab El-Sayed Ahmed El-Kady
Youssef Mohamed Salem
