#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
maze.py - the maze itself, plus the "problem setup" functions.
================================================================

OWNER: the problem-setup team member.  No search algorithm lives in this file.

المالك: عضو "إعداد المشكلة". لا توجد أي خوارزمية في هذا الملف.

What is in here
---------------
1. The Maze object: a rectangular grid of cells. Every cell is either a WALL
   or a FREE passage. Two special cells are marked: START and GOAL.
2. Loading and saving a maze as text ('#' wall, '.' free, 'S' start, 'G' goal),
   plus four built-in mazes and a random maze generator.
3. The PROBLEM SETUP section at the bottom: the two functions that every
   algorithm in this project uses and that none of them re-implements:
       get_children(maze, state)      -> [(next_state, step_cost, action), ...]
       reconstruct_path(parents, ...) -> the list of cells from start to goal
   These two functions know nothing about BFS, DFS, A*, UCS or GA. They only
   know the rules of the maze. That is exactly why they are a separate job.

شرح بالعربي
-----------
المتاهة شبكة، كل خلية يا إما حيطة (WALL) يا إما ممر (FREE)، وفي خلية بداية
وخلية هدف. أي خوارزمية بحث محتاجة حاجتين بس:
  (1) دالة ترجع الجيران المتاحين من أي خلية  ->  get_children
  (2) دالة ترجع المسار الكامل بعد ما نوصل للهدف ->  reconstruct_path
الحاجتين دول موجودين في قسم PROBLEM SETUP تحت، وكل الخوارزميات الخمسة
بتستعملهم زي ما هم. يعني لو حد سأل "مين عمل إعداد المشكلة؟" الإجابة عضو
واحد بس، ولو سأل "إزاي الخوارزمية عارفة الجيران؟" الإجابة من هنا.
"""

from __future__ import annotations

import random
from typing import Dict, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------------------
# Cell values used inside the grid
# ---------------------------------------------------------------------------
WALL = 1          # a wall: you cannot stand on it
FREE = 0          # a free passage: you can stand on it

# The four moves, in a FIXED order. The order matters for DFS: DFS explores
# the first child first, so a different order gives a different (still valid)
# path. Keeping it fixed makes every run reproducible.
# (row_delta, col_delta, action_name)
MOVES: Tuple[Tuple[int, int, str], ...] = (
    (-1, 0, "U"),   # up
    (1, 0, "D"),    # down
    (0, -1, "L"),   # left
    (0, 1, "R"),    # right
)

# A state is just a cell: (row, column). Rows grow downwards, columns rightwards.
State = Tuple[int, int]


# ---------------------------------------------------------------------------
# The maze object
# ---------------------------------------------------------------------------
class Maze:
    """A rectangular grid with walls, one start cell and one goal cell.

    The grid is stored as a list of rows, each row a list of ints
    (WALL or FREE). Start and goal are stored separately as (row, col)
    so the grid itself never needs special characters.
    """

    def __init__(self, grid: List[List[int]], start: State, goal: State,
                 name: str = "maze"):
        if not grid or not grid[0]:
            raise ValueError("the maze grid is empty")
        width = len(grid[0])
        if any(len(row) != width for row in grid):
            raise ValueError("every row of the maze must have the same length")

        self.grid = [list(row) for row in grid]   # private copy
        self.start = tuple(start)
        self.goal = tuple(goal)
        self.name = name

        if not self.in_bounds(*self.start):
            raise ValueError("start cell is outside the maze: %r" % (self.start,))
        if not self.in_bounds(*self.goal):
            raise ValueError("goal cell is outside the maze: %r" % (self.goal,))
        if self.is_wall(*self.start):
            raise ValueError("start cell is a wall: %r" % (self.start,))
        if self.is_wall(*self.goal):
            raise ValueError("goal cell is a wall: %r" % (self.goal,))

    # -- basic geometry ----------------------------------------------------
    @property
    def rows(self) -> int:
        return len(self.grid)

    @property
    def cols(self) -> int:
        return len(self.grid[0])

    @property
    def size(self) -> Tuple[int, int]:
        return self.rows, self.cols

    def in_bounds(self, row: int, col: int) -> bool:
        return 0 <= row < self.rows and 0 <= col < self.cols

    def is_wall(self, row: int, col: int) -> bool:
        return self.grid[row][col] == WALL

    def is_free(self, row: int, col: int) -> bool:
        return self.grid[row][col] == FREE

    # -- text input / output ----------------------------------------------
    @classmethod
    def from_text(cls, text: str, name: str = "maze") -> "Maze":
        """Build a maze from text.

        '#' = wall, anything else = free passage ('S' start, 'G' goal).
        Leading and trailing blank lines are ignored, so the triple-quoted
        mazes below can start on the line after the quotes.
        """
        lines = text.strip("\n").splitlines()
        lines = [line for line in lines if line.strip() != ""]
        if not lines:
            raise ValueError("empty maze text")

        grid: List[List[int]] = []
        start: Optional[State] = None
        goal: Optional[State] = None
        for r, line in enumerate(lines):
            row = []
            for c, ch in enumerate(line):
                if ch == "#":
                    row.append(WALL)
                else:
                    row.append(FREE)
                    if ch in ("S", "s"):
                        start = (r, c)
                    elif ch in ("G", "g"):
                        goal = (r, c)
            grid.append(row)

        if start is None or goal is None:
            raise ValueError("the maze text needs one 'S' (start) and one 'G' (goal)")
        return cls(grid, start, goal, name=name)

    @classmethod
    def from_file(cls, path: str) -> "Maze":
        with open(path, "r", encoding="utf-8") as handle:
            return cls.from_text(handle.read(), name=path)

    def to_text(self) -> str:
        """Give the maze back as text, so it can be saved or printed."""
        out = []
        for r in range(self.rows):
            line = []
            for c in range(self.cols):
                if (r, c) == self.start:
                    line.append("S")
                elif (r, c) == self.goal:
                    line.append("G")
                elif self.grid[r][c] == WALL:
                    line.append("#")
                else:
                    line.append(".")
            out.append("".join(line))
        return "\n".join(out)

    def __str__(self) -> str:
        return self.to_text()

    def __repr__(self) -> str:
        return "Maze(name=%r, size=%dx%d, start=%r, goal=%r)" % (
            self.name, self.rows, self.cols, self.start, self.goal)


# ---------------------------------------------------------------------------
# Built-in mazes
# ---------------------------------------------------------------------------
# Every maze below is a real grid: '#' wall, '.' free, 'S' start, 'G' goal.
# They are generated with a "recursive backtracker" and then a few walls are
# knocked out so there are cycles (more than one route). Cycles matter for the
# comparison: with several routes, DFS can end up with a much longer path
# while BFS / UCS / A* stay optimal.
#
#   tiny    11x11  - for a quick demo in front of the class
#   small   15x15  - the default for a fast run
#   medium  21x21  - meets the 20x20 minimum
#   big     31x31  - the main maze of the project
#
BUILTIN_MAZES: Dict[str, str] = {
    "tiny": """
###########
#S..#.....#
#.#.#.###.#
#...#.#...#
#.###.#..##
#...#.#...#
#.#...###.#
#.#.#.#...#
#.#.#.#..##
#.....#..G#
###########
""",
    "small": """
###############
#S....#.#.....#
#####...#.#.###
#...#.#...#...#
###...###.###.#
#...#...#...#.#
#.#.###.#####.#
#.#...#.....#.#
#.#########.#.#
#.#.........#.#
#.#.#.#.#####.#
#...#.#.#.....#
#.###.#.#.#.#.#
#...#.....#..G#
###############
""",
    "medium": """
#####################
#S......#...#.......#
#####.#.#.#.#..####.#
#.......#.#.......#.#
#.#######.#.#####.#.#
#.#.......#...#...#.#
#.###.#.#.###.#.###.#
#.....#...#.#...#.#.#
#.#.#######.#####.#.#
#.....#.#.....#.....#
###.#.#.#.#.###.#####
#...#...#.#.....#...#
#.###.###.#.##.##.#.#
#...#.....#.......#.#
#.#.#.#.#######.#.###
#...#.#.......#.....#
#.#.#########.###.#.#
#.#.....#.....#...#.#
#.###.###.#####.#.#.#
#...#...........#..G#
#####################
""",
    "big": """
###############################
#S..#...........#.............#
#.#.#.#.#########.#######.###.#
#...#...#.........#.....#...#.#
#.###.###.#.#.#.#####.#.###.#.#
#.#.....#.......#...#.#.#.....#
#.#####.#...###.#.#.###.#.###.#
#.#.....#.#.....#.#.#...#.....#
#...#####.#####.#.#.#.#.#.###.#
#.#.......#...#...#...#.#...#.#
#.###.#####.#.###.#######.#.###
#...#.#.....#.#...#.....#.....#
#.#.#.#.#####.##.##.###.###.#.#
#...#.#.#...#.....#...#...#...#
#.###.#.#.#.####......###.###.#
#.#...#.#.#.#.....#...#.......#
#.###.#.#.###.#####.#.#######.#
#.#...........#.....#...#.....#
#...#####.#..##########.#.#.###
#...#.#...#.......#.....#...#.#
#####.#.###.#.#.#.#.#####.###.#
#.....#.#...#.#.#...#.#.......#
#.#.#.#.#####.#.#.###.#.###...#
#...#.#.......#.......#...#.#.#
#.#.#.#########.#.#.#.###.#.#.#
#.#...#.........#.#.......#.#.#
#.#.###.#.###.#.#.#.##.####.###
#.#.#...#.....#.#...#...#.....#
#.#.#.###.##.##.#.#.#.#.#####.#
#.#.....#....................G#
###############################
""",
}

# The maze used when the user does not choose one.
MAIN_MAZE = "big"


def maze_names() -> List[str]:
    """Names of the built-in mazes, smallest first."""
    return ["tiny", "small", "medium", "big"]


def get_builtin(name: str) -> Maze:
    """Return one of the built-in mazes by name."""
    if name not in BUILTIN_MAZES:
        raise KeyError("unknown maze %r, choose one of %s" % (name, maze_names()))
    return Maze.from_text(BUILTIN_MAZES[name], name=name)


def generate_maze(rows: int = 31, cols: int = 31, seed: Optional[int] = None,
                  extra_openings: float = 0.12) -> Maze:
    """Create a random maze with a recursive backtracker.

    The maze is a perfect maze at first (exactly one route between any two
    cells), then `extra_openings` of the walls are knocked out so there are
    cycles. Rows and cols should be odd numbers.
    """
    rows = rows if rows % 2 == 1 else rows + 1
    cols = cols if cols % 2 == 1 else cols + 1
    rng = random.Random(seed)
    grid = [[WALL] * cols for _ in range(rows)]

    def carve(r: int, c: int) -> None:
        grid[r][c] = FREE
        directions = [(0, 2), (0, -2), (2, 0), (-2, 0)]
        rng.shuffle(directions)
        for dr, dc in directions:
            nr, nc = r + dr, c + dc
            if 0 < nr < rows - 1 and 0 < nc < cols - 1 and grid[nr][nc] == WALL:
                grid[r + dr // 2][c + dc // 2] = FREE
                carve(nr, nc)

    # carve() recurses once per cell; a 31x31 maze is fine, but a very large
    # one could hit Python's recursion limit, so raise it a little.
    import sys
    old_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old_limit, rows * cols + 100))
    try:
        carve(1, 1)
    finally:
        sys.setrecursionlimit(old_limit)

    for r in range(1, rows - 1):
        for c in range(1, cols - 1):
            if grid[r][c] == WALL and rng.random() < extra_openings:
                horizontal = grid[r][c - 1] == FREE and grid[r][c + 1] == FREE
                vertical = grid[r - 1][c] == FREE and grid[r + 1][c] == FREE
                if horizontal != vertical:      # keep corridors, not halls
                    grid[r][c] = FREE

    grid[1][1] = FREE
    grid[rows - 2][cols - 2] = FREE
    return Maze(grid, (1, 1), (rows - 2, cols - 2), name="random-%dx%d" % (rows, cols))


# ===========================================================================
#                          PROBLEM  SETUP
# ===========================================================================
# Everything below is the "problem setup" part of the project. It is the only
# place that knows what a legal move is. Each algorithm file calls these two
# functions and never walks the grid by itself.
#
# عربي: من هنا لآخر الملف هو شغل "إعداد المشكلة" فقط.
# ===========================================================================

def get_children(maze: Maze, state: State) -> List[Tuple[State, float, str]]:
    """Return the children of a state: every cell you can step to from here.

    The result is a list of (next_state, step_cost, action):
        next_state - the neighbouring cell, e.g. (3, 4)
        step_cost  - what that single move costs. Always 1.0 in this project
                     (every step costs the same), which is what makes BFS and
                     UCS produce the same path length.
        action     - 'U' / 'D' / 'L' / 'R', useful when printing the path.

    A neighbour is a child only if it is inside the maze and not a wall.
    Moves are up, down, left, right - never diagonal - so the distance
    between two cells that the heuristic uses is the Manhattan distance.

    This is the ONLY function that decides what a legal move is. If the
    project later allowed diagonal moves, this function is the only place
    that would change (and the A* heuristic would have to change too).
    """
    children: List[Tuple[State, float, str]] = []
    row, col = state
    for d_row, d_col, action in MOVES:
        next_row, next_col = row + d_row, col + d_col
        if not maze.in_bounds(next_row, next_col):
            continue                      # outside the grid
        if maze.is_wall(next_row, next_col):
            continue                      # a wall is not a legal move
        children.append(((next_row, next_col), 1.0, action))
    return children


def get_neighbors(maze: Maze, state: State) -> List[State]:
    """The same thing as get_children, but only the cells (no cost, no action).

    Kept because the assignment asks for a "neighbours" function by name and
    because it is handy when drawing the maze. Algorithms should use
    get_children() so they also get the step cost.
    """
    return [child for child, _cost, _action in get_children(maze, state)]


def reconstruct_path(parents: Dict[State, Optional[State]], start: State,
                     goal: State) -> Optional[List[State]]:
    """Walk backwards from the goal to the start and return the path forward.

    `parents` maps every visited state to the state it was reached from;
    the start maps to None. This works for BFS, DFS, UCS and A* without
    changing a single line, because all four of them remember the parent of
    every state they discover. GA does not use it: a GA path is a sequence of
    moves, so it is already known in order (see ga.py).

    Returns None if the goal was never reached.
    """
    if goal not in parents:
        return None
    path: List[State] = []
    state: Optional[State] = goal
    while state is not None:
        path.append(state)
        state = parents[state]
    path.reverse()
    if not path or path[0] != start:
        return None
    return path


def path_cost(maze: Maze, path: Sequence[State]) -> float:
    """Total cost of a finished path (sum of the step costs of its moves)."""
    total = 0.0
    for current, nxt in zip(path, path[1:]):
        children = dict((child, cost) for child, cost, _a in get_children(maze, current))
        if nxt not in children:
            raise ValueError("path is not continuous at %r -> %r" % (current, nxt))
        total += children[nxt]
    return total


def is_valid_path(maze: Maze, path: Optional[Sequence[State]]) -> bool:
    """True when `path` is a real walk from start to goal through free cells.

    Used by the self-check in main.py (--verify) and by the GUI, so a wrong
    path can never be shown as a result.
    """
    if not path:
        return False
    if path[0] != maze.start or path[-1] != maze.goal:
        return False
    for row, col in path:
        if not maze.in_bounds(row, col) or maze.is_wall(row, col):
            return False
    for (r1, c1), (r2, c2) in zip(path, path[1:]):
        if abs(r1 - r2) + abs(c1 - c2) != 1:      # must be one step, not diagonal
            return False
    return True


def manhattan(a: State, b: State) -> int:
    """Distance in grid steps if there were no walls (the A* heuristic)."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


if __name__ == "__main__":
    # Small sanity check: python maze.py
    for name in maze_names():
        maze = get_builtin(name)
        print("%-7s %2d x %2d   start=%r goal=%r  children(start)=%d"
              % (name, maze.rows, maze.cols, maze.start, maze.goal,
                 len(get_children(maze, maze.start))))
