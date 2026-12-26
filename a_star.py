#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
a_star.py - A* search
=====================

OWNER: one team member.  This file contains A* and nothing else.

The idea in one line
--------------------
Like UCS, but instead of ordering the frontier by the cost so far (g) it orders
it by g + h, where h is a guess of the remaining distance. The guess pulls the
search towards the goal, so A* expands far fewer cells than UCS while still
returning the optimal path - as long as the guess never overestimates.

Data structure
--------------
A PRIORITY QUEUE (heapq) ordered by f = g + h, plus
  - `best_g`: the cheapest known cost to reach each cell, and
  - `parents`: the cell we came from, for rebuilding the path.
Each heap entry is (f, tie_break, cell).

The heuristic
-------------
    h(cell) = |row - goal_row| + |col - goal_col|      (Manhattan distance)

Why it is admissible (never overestimates): the maze only allows up, down,
left and right moves, one cell at a time. Every move changes the Manhattan
distance to the goal by exactly 1 (it can go down by 1, or up by 1, never
more). So no path of N steps can be shorter than the Manhattan distance, and
h is always <= the true remaining cost.

Why it is consistent (monotone): h(a) <= 1 + h(b) for every legal move a -> b,
which is the triangle inequality for Manhattan distance. Consistency means
that once a cell is expanded its g is final, so no reopening is needed.

If the maze allowed diagonal moves, this heuristic would overestimate and A*
could return a non-optimal path - the heuristic would have to change with
get_children(). The two must always agree.

Complexity
----------
Time  : exponential in the worst case, but with an admissible heuristic it is
        O(E) when h is perfect. On a maze it is much better than UCS/BFS.
Space : O(V) - it keeps every visited cell in memory. That is A*'s real cost.

Complete?  Yes (finite maze, positive costs, we keep a closed set).
Optimal?   Yes, because h is admissible. In the table A* and UCS always match
           in path length, and A* expands fewer cells.

شرح بالعربي
-----------
A* زي UCS لكن بترتب الطابور بـ f = g + h، حيث g التكلفة اللي دفعناها لحد
دلوقتي، و h تخمين للمسافة الباقية. هنا h = مسافة مانهاتن (فرق الصفوف +
فرق الأعمدة). التخمين ده بيشد البحث ناحية الهدف، فبتوسّع خلايا أقل بكتير
من UCS، وبرضه بترجع أقصر مسار لأن h عمرها ما بتكبر عن الحقيقة.

أسئلة متوقعة في المناقشة
-----------------------
1) إيه شرط إن A* ترجع الحل الأمثل؟
   إن h تكون "مقبولة" (admissible): ما تقدّرش أكتر من التكلفة الحقيقية.
   مسافة مانهاتن كده لأن كل خطوة بتغيّرها بواحد على الأكثر.
2) لو استخدمنا مسافة الخط المستقيم بدل مانهاتن؟
   هتفضل مقبولة (أصغر من مانهاتن)، لكنها أضعف: بتوسّع خلايا أكتر لأنها
   أقل دقة في شبكة ممنوع فيها الحركة القطرية.
3) إمتى A* تبقى أسوأ من BFS؟
   لو h مبالغة (overestimate) مش هتبقى مثالية، ولو h غلط تمامًا هتتحول
   لبحث أعمى وتاكل ذاكرة كبيرة. وبرضه الذاكرة: A* بتحتفظ بكل الخلايا.
"""

from __future__ import annotations

import heapq
import time
from typing import Dict, List, Optional, Tuple

from maze import Maze, get_children, manhattan, reconstruct_path
from result import SearchResult

NAME = "A*"


def heuristic(maze: Maze, state: Tuple[int, int],
              goal: Tuple[int, int]) -> float:
    """Manhattan distance to the goal: admissible and consistent for a maze."""
    return float(manhattan(state, goal))


def solve(maze: Maze, start: Optional[Tuple[int, int]] = None,
          goal: Optional[Tuple[int, int]] = None,
          record_explored: bool = True) -> SearchResult:
    """A* search from `start` to `goal` (defaults: the maze's own)."""
    start = maze.start if start is None else start
    goal = maze.goal if goal is None else goal

    started = time.perf_counter()

    counter = 0
    frontier: List[Tuple[float, int, Tuple[int, int]]] = [
        (heuristic(maze, start, goal), counter, start)]
    best_g: Dict[Tuple[int, int], float] = {start: 0.0}
    parents: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {start: None}
    closed: set = set()
    explored: List[Tuple[int, int]] = []
    nodes_expanded = 0
    heuristic_calls = 1

    while frontier:
        f, _order, state = heapq.heappop(frontier)      # smallest f first

        if state in closed:                             # already finished
            continue
        closed.add(state)
        nodes_expanded += 1
        if record_explored:
            explored.append(state)

        if state == goal:
            path = reconstruct_path(parents, start, goal)
            return SearchResult.finished(
                NAME, path, nodes_expanded, time.perf_counter() - started,
                explored, extra={"heuristic_calls": heuristic_calls})

        g = best_g[state]
        for child, step_cost, _action in get_children(maze, state):
            new_g = g + step_cost
            if new_g < best_g.get(child, float("inf")):
                best_g[child] = new_g
                parents[child] = state
                counter += 1
                heuristic_calls += 1
                h = heuristic(maze, child, goal)
                heapq.heappush(frontier, (new_g + h, counter, child))

    return SearchResult.finished(NAME, None, nodes_expanded,
                                 time.perf_counter() - started, explored,
                                 extra={"heuristic_calls": heuristic_calls})
