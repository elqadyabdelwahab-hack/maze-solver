#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bfs.py - Breadth-First Search
=============================

OWNER: one team member.  This file contains BFS and nothing else.

The idea in one line
--------------------
Explore the maze ring by ring: first every cell 1 step from the start, then
every cell 2 steps away, and so on. The first time you touch the goal, the
path you took is the shortest one (in number of steps).

Data structure
--------------
A QUEUE (collections.deque), first in / first out. That is the whole trick:
a queue gives you the "ring by ring" order. A stack would give you DFS.
We also keep a dict `parents` (which cell led to which) so the path can be
rebuilt at the end, and a set of seen cells so nobody is added twice.

Complexity
----------
Time  : O(b^d) worst case, where b is the branching factor (<= 4 in a maze)
        and d is the depth of the goal. In practice O(V + E) over the cells.
Space : O(b^d) - BFS keeps a whole "ring" in memory, which is its weak spot
        on big mazes. On a 31x31 maze it is nothing.

Complete?  Yes. If a path exists, BFS finds it.
Optimal?   Yes, when every step costs the same (it does here: cost 1).
           With different costs BFS is only optimal in number of steps, not in
           total cost - that is the reason UCS exists.

شرح بالعربي
-----------
BFS بتمشي على المتاهة "حلقة حلقة": كل الخلايا اللي على بعد خطوة، بعدين اللي
على بعد خطوتين، وهكذا. بنستخدم طابور (Queue): اللي بيدخل الأول بيطلع الأول.
أول مرة نوصل للهدف، المسار بيكون أقصر مسار ممكن. دايمًا بتلاقي حل لو موجود،
لكن بتاكل ذاكرة أكتر من DFS لأنها بتحتفظ بحلقة كاملة.

أسئلة متوقعة في المناقشة
-----------------------
1) ليه BFS مثالية؟
   لأنها بتوصل لأي خلية عند العمق d قبل أي خلية عند العمق d+1، فأول وصول
   للهدف لازم يكون بأقل عدد خطوات.
2) امتى DFS تكسبها؟
   لما المتاهة كبيرة والذاكرة قليلة: DFS بتحتفظ بمسار واحد بس، BFS بتحتفظ
   بحلقة كاملة.
3) لو كل خطوة ليها تكلفة مختلفة؟
   BFS هتطلع مسار بأقل عدد خطوات، مش أقل تكلفة. هنا بنستخدم UCS.
"""

from __future__ import annotations

import time
from collections import deque
from typing import List, Optional, Tuple

from maze import Maze, get_children, reconstruct_path
from result import SearchResult

NAME = "BFS"


def solve(maze: Maze, start: Optional[Tuple[int, int]] = None,
          goal: Optional[Tuple[int, int]] = None,
          record_explored: bool = True) -> SearchResult:
    """Breadth-first search from `start` to `goal` (defaults: the maze's own)."""
    start = maze.start if start is None else start
    goal = maze.goal if goal is None else goal

    started = time.perf_counter()

    # The frontier: a queue. Everything in it has been discovered but not
    # expanded yet, and it is ordered by distance from the start.
    frontier = deque([start])

    # parents[cell] = the cell we came from. The start has no parent.
    # Putting the start in `parents` here is also our "seen" marker:
    # a cell is queued exactly once.
    parents = {start: None}
    explored: List[Tuple[int, int]] = []
    nodes_expanded = 0

    while frontier:
        state = frontier.popleft()          # take the OLDEST cell (FIFO)
        nodes_expanded += 1
        if record_explored:
            explored.append(state)

        if state == goal:                   # first arrival = shortest path
            path = reconstruct_path(parents, start, goal)
            return SearchResult.finished(NAME, path, nodes_expanded,
                                         time.perf_counter() - started, explored)

        for child, _cost, _action in get_children(maze, state):
            if child not in parents:        # never seen before
                parents[child] = state
                frontier.append(child)      # join the back of the queue

    # The queue emptied and the goal was never reached: no path exists.
    return SearchResult.finished(NAME, None, nodes_expanded,
                                 time.perf_counter() - started, explored)
