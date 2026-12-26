#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
main.py - run the maze with the five algorithms.
================================================

This is the file the team runs. It has two modes:

    python main.py                     solve the main maze with all five and
                                       print the comparison table
    python main.py --gui               open the window (the bonus part)

Useful options
--------------
    --maze tiny|small|medium|big       which built-in maze
    --all-mazes                        run every built-in maze, one table each
    --algo BFS                         run only one algorithm
    --verify                           self-check: are the paths real, are the
                                       optimal algorithms really optimal?
    --show-path                        print the path as moves (U D L R)
    --random 25                        make a random 25x25 maze instead
    --seed 12345                       seed for the random maze and for the GA
    --json                             print the table as JSON (used to build
                                       the README)

    python main.py --gui --maze big --algo A* --animate
                                       open the window already solving

الاستخدام بالعربي: شغّل `python main.py` عشان تشوف جدول المقارنة،
و`python main.py --gui` عشان تفتح الواجهة الرسومية.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Dict, List, Optional

import maze as maze_lib
from result import SearchResult

# Each algorithm lives in its own file and exposes the same solve() function.
# This dict is the only place that ties the five files together.
import bfs
import dfs
import ucs
import a_star
import ga

ALGORITHMS: Dict[str, object] = {
    "BFS": bfs.solve,
    "DFS": dfs.solve,
    "UCS": ucs.solve,
    "A*": a_star.solve,
    "GA": ga.solve,
}

# The order used everywhere: it goes from the simplest idea to the cleverest.
ALGORITHM_ORDER: List[str] = ["BFS", "DFS", "UCS", "A*", "GA"]

# The ones that must return the shortest path (A* needs its admissible
# heuristic to keep this promise; the self-check proves it does).
OPTIMAL_ALGORITHMS = ("BFS", "UCS", "A*")


# ---------------------------------------------------------------------------
# Running the algorithms
# ---------------------------------------------------------------------------
def run_one(name: str, maze, seed: int = ga.DEFAULT_SEED,
            record_explored: bool = True) -> SearchResult:
    """Run one algorithm on one maze and return its result."""
    solve = ALGORITHMS[name]
    if name == "GA":
        return solve(maze, seed=seed, record_explored=record_explored)
    return solve(maze, record_explored=record_explored)


def run_all(maze, seed: int = ga.DEFAULT_SEED,
            record_explored: bool = True) -> List[SearchResult]:
    """Run all five algorithms on the same maze, in the fixed order."""
    return [run_one(name, maze, seed=seed, record_explored=record_explored)
            for name in ALGORITHM_ORDER]


# ---------------------------------------------------------------------------
# Printing
# ---------------------------------------------------------------------------
def print_table(maze, results: List[SearchResult]) -> None:
    """Print the comparison table the assignment asks for."""
    headers = ("Algorithm", "Path?", "Length", "Cost", "Expanded", "Time")
    rows = [r.row() for r in results]

    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    print()
    print("Maze: %s  (%d x %d)   start=%s   goal=%s"
          % (maze.name, maze.rows, maze.cols, maze.start, maze.goal))
    print(line)
    print("| " + " | ".join(h.ljust(w) for h, w in zip(headers, widths)) + " |")
    print(line)
    for row in rows:
        print("| " + " | ".join(c.ljust(w) for c, w in zip(row, widths)) + " |")
    print(line)
    print("Length = cells in the path (start and goal included), "
          "Cost = sum of step costs = Length - 1.")
    print("Expanded = states taken out of the frontier. "
          "Time = seconds spent inside the algorithm.")
    print()


def print_paths(results: List[SearchResult]) -> None:
    """Print each path as a string of moves, which is easy to read out loud."""
    for result in results:
        if result.found:
            print("%-4s (%3d moves): %s"
                  % (result.algorithm, result.path_length - 1, result.moves()))
        else:
            print("%-4s no path found" % result.algorithm)
    print()


# ---------------------------------------------------------------------------
# The self-check
# ---------------------------------------------------------------------------
def verify(seed: int = ga.DEFAULT_SEED) -> bool:
    """Prove the numbers are honest. Returns True when everything passes.

    Checks, on every built-in maze:
      1. a returned path is a real walk: start, goal, free cells, one step at
         a time;
      2. if one algorithm finds a path, all of them do;
      3. BFS, UCS and A* all return the same, shortest, cost;
      4. DFS and GA never return something shorter than the optimum (that
         would mean the optimum is wrong) - they may return longer;
      5. every algorithm did some work (nodes_expanded > 0).
    """
    problems: List[str] = []
    print("Self-check on the built-in mazes (seed %d)\n" % seed)

    for name in maze_lib.maze_names():
        maze = maze_lib.get_builtin(name)
        results = run_all(maze, seed=seed)
        by_name = {r.algorithm: r for r in results}
        print("  %-7s %2dx%-2d" % (name, maze.rows, maze.cols))

        for result in results:
            if result.found and not maze_lib.is_valid_path(maze, result.path):
                problems.append("%s/%s: the path is not a legal walk"
                                % (name, result.algorithm))
            if result.nodes_expanded <= 0:
                problems.append("%s/%s: nodes_expanded is not positive"
                                % (name, result.algorithm))

        found = [r.algorithm for r in results if r.found]
        if found and len(found) != len(results):
            missing = [r.algorithm for r in results if not r.found]
            problems.append("%s: %s found a path but %s did not"
                            % (name, ", ".join(found), ", ".join(missing)))

        if not by_name["BFS"].found:
            print("           no path exists on this maze - nothing to compare")
            continue

        optimum = by_name["BFS"].path_cost
        for algo in OPTIMAL_ALGORITHMS:
            if by_name[algo].path_cost != optimum:
                problems.append("%s/%s: cost %g but the shortest is %g"
                                % (name, algo, by_name[algo].path_cost, optimum))
        for algo in ("DFS", "GA"):
            if by_name[algo].found and by_name[algo].path_cost < optimum:
                problems.append("%s/%s: cost %g is below the optimum %g - "
                                "one of the two is wrong"
                                % (name, algo, by_name[algo].path_cost, optimum))

        print("           optimum cost %d   |   " % optimum
              + "   ".join("%s %s" % (r.algorithm,
                                      ("%d" % r.path_cost) if r.found else "-")
                           for r in results))

    print()
    if problems:
        print("FAILED - %d problem(s):" % len(problems))
        for problem in problems:
            print("  - " + problem)
        return False
    print("All checks passed: every path is legal, BFS/UCS/A* agree on the "
          "shortest cost, DFS and GA are never shorter than the optimum.")
    return True


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Maze solver with five algorithms: BFS, DFS, UCS, A* and GA.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
               "  python main.py\n"
               "  python main.py --maze medium --show-path\n"
               "  python main.py --all-mazes\n"
               "  python main.py --verify\n"
               "  python main.py --gui --animate\n")
    parser.add_argument("--maze", default=maze_lib.MAIN_MAZE,
                        choices=maze_lib.maze_names(),
                        help="built-in maze to use (default: %(default)s)")
    parser.add_argument("--all-mazes", action="store_true",
                        help="run every built-in maze")
    parser.add_argument("--algo", choices=ALGORITHM_ORDER,
                        help="run only this algorithm")
    parser.add_argument("--show-path", action="store_true",
                        help="also print each path as moves (U D L R)")
    parser.add_argument("--random", type=int, metavar="SIZE",
                        help="use a random SIZE x SIZE maze instead")
    parser.add_argument("--seed", type=int, default=ga.DEFAULT_SEED,
                        help="seed for the random maze and the GA "
                             "(default: %(default)s)")
    parser.add_argument("--verify", action="store_true",
                        help="run the self-check and exit")
    parser.add_argument("--list", action="store_true",
                        help="list the built-in mazes and exit")
    parser.add_argument("--json", action="store_true",
                        help="print the results as JSON instead of a table")
    parser.add_argument("--gui", action="store_true", help="open the window")
    parser.add_argument("--animate", action="store_true",
                        help="with --gui: animate the search")
    parser.add_argument("--demo", action="store_true",
                        help="with --gui: run all five algorithms one after "
                             "another, for a presentation")
    return parser


def pick_maze(args) -> "maze_lib.Maze":
    if args.random:
        return maze_lib.generate_maze(args.random, args.random, seed=args.seed)
    return maze_lib.get_builtin(args.maze)


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)

    if args.list:
        for name in maze_lib.maze_names():
            maze = maze_lib.get_builtin(name)
            print("%-7s %2d x %2d" % (name, maze.rows, maze.cols))
        return 0

    if args.verify:
        return 0 if verify(seed=args.seed) else 1

    if args.gui:
        import gui                       # imported here so the CLI works even
        return gui.run(maze_name=args.maze,      # on a machine without tkinter
                       algorithm=args.algo or "A*",
                       animate=args.animate,
                       demo=args.demo)

    # -- plain command line ------------------------------------------------
    if args.all_mazes:
        mazes = [maze_lib.get_builtin(name) for name in maze_lib.maze_names()]
    else:
        mazes = [pick_maze(args)]

    payload = []
    for maze in mazes:
        if args.algo:
            results = [run_one(args.algo, maze, seed=args.seed)]
        else:
            results = run_all(maze, seed=args.seed)
        if args.json:
            payload.append({
                "maze": maze.name,
                "rows": maze.rows,
                "cols": maze.cols,
                "start": list(maze.start),
                "goal": list(maze.goal),
                "results": [{
                    "algorithm": r.algorithm,
                    "found": r.found,
                    "path_length": r.path_length,
                    "path_cost": r.path_cost,
                    "nodes_expanded": r.nodes_expanded,
                    "time_ms": round(r.time_taken * 1000.0, 3),
                    "extra": r.extra,
                } for r in results],
            })
        else:
            print_table(maze, results)
            if args.show_path:
                print_paths(results)

    if args.json:
        print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
