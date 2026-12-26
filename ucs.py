#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ucs.py - Uniform Cost Search
============================

OWNER: one team member.  This file contains UCS and nothing else.

The idea in one line
--------------------
Always expand the frontier cell you can reach with the CHEAPEST total cost so
far, no matter how many steps it took. Stop when you take the goal out of the
frontier.

Data structure
--------------
A PRIORITY QUEUE (heapq), ordered by g = the real cost from the start to that
cell. heapq always hands you the smallest item, so the cheapest cell comes
out first. Each entry is (g, tie_break, cell); the tie-break number stops
Python from ever comparing two cells.

Complexity
----------
Time  : O(b^(1 + floor(C*/e))) in the worst case, where C* is the cost of the
        best path and e the smallest step cost. In a maze with unit costs it
        behaves like BFS: O(V log V) with a heap.
Space : O(V) - it keeps the whole frontier in the heap.

Complete?  Yes, as long as every step costs more than zero.
Optimal?   Yes, always - that is the whole point of UCS. It is optimal even
           when steps have different costs, which is where BFS fails.

Difference from BFS in this project
-----------------------------------
Every step costs 1, so UCS and BFS return the same path length. The difference
you can see in the table is the ORDER of expansion and the node count: UCS
orders by cost and can expand a different (usually slightly larger) set of
cells. Change one step's cost in get_children and the two results separate.

شرح بالعربي
-----------
UCS بتوسّع دايمًا الخلية اللي تكلفتها الحالية أقل. بنستخدم طابور أولوية
(Heap): أقل تكلفة تطلع الأول. مش بتدور على "أقل عدد خطوات" زي BFS، لكن
"أقل تكلفة". في مشروعنا كل خطوة تكلفتها 1، فالنتيجة نفس طول مسار BFS،
والفرق الحقيقي يبان لو الخطوات ليها تكاليف مختلفة.

أسئلة متوقعة في المناقشة
-----------------------
1) إيه الفرق بين UCS و BFS؟
   BFS بتقيس عدد الخطوات، UCS بتقيس التكلفة. لو كل الخطوات بنفس التكلفة
   النتيجة واحدة، لو مختلفة UCS هي اللي صح.
2) ليه UCS مثالية؟
   لأنها بتوسّع الخلايا بترتيب تصاعدي للتكلفة، فأول ما تطلع الهدف من
   الطابور تكون دي أرخص تكلفة ممكنة.
3) إيه عيبها؟
   بتوسّع في كل الاتجاهات (زي دايرة) لأنها مش عارفة فين الهدف، فبتعمل
   شغل أكتر بكتير من A*.
"""

from __future__ import annotations

import heapq
import time
from typing import Dict, List, Optional, Tuple

from maze import Maze, get_children, reconstruct_path
from result import SearchResult

NAME = "UCS"


def solve(maze: Maze, start: Optional[Tuple[int, int]] = None,
          goal: Optional[Tuple[int, int]] = None,
          record_explored: bool = True) -> SearchResult:
    """Uniform cost search from `start` to `goal` (defaults: the maze's own)."""
    start = maze.start if start is None else start
    goal = maze.goal if goal is None else goal

    started = time.perf_counter()

    counter = 0                                  # tie-break, never compared
    frontier: List[Tuple[float, int, Tuple[int, int]]] = [(0.0, counter, start)]
    best_cost: Dict[Tuple[int, int], float] = {start: 0.0}
    parents: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {start: None}
    explored: List[Tuple[int, int]] = []
    nodes_expanded = 0

    while frontier:
        cost, _order, state = heapq.heappop(frontier)   # cheapest cell

        # A cell can be pushed more than once with a worse cost. When that
        # older, more expensive copy comes out, skip it: we already expanded
        # a cheaper way of reaching the same cell.
        if cost > best_cost.get(state, float("inf")):
            continue

        nodes_expanded += 1
        if record_explored:
            explored.append(state)

        if state == goal:                        # cheapest way to the goal
            path = reconstruct_path(parents, start, goal)
            return SearchResult.finished(NAME, path, nodes_expanded,
                                         time.perf_counter() - started, explored)

        for child, step_cost, _action in get_children(maze, state):
            new_cost = cost + step_cost
            if new_cost < best_cost.get(child, float("inf")):
                best_cost[child] = new_cost
                parents[child] = state
                counter += 1
                heapq.heappush(frontier, (new_cost, counter, child))

    return SearchResult.finished(NAME, None, nodes_expanded,
                                 time.perf_counter() - started, explored)
