#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dfs.py - Depth-First Search
===========================

OWNER: one team member.  This file contains DFS and nothing else.

The idea in one line
--------------------
Go as deep as you can along one corridor; when you hit a dead end, back up to
the last junction and try the next corridor. You stop the first time you stand
on the goal.

Data structure
--------------
A STACK (a plain Python list, with append / pop from the end), last in /
first out. Replace the stack with a queue and DFS becomes BFS - that single
line is the difference. We also keep `parents` for the path and a `seen` set
so a cell is pushed only once.

Complexity
----------
Time  : O(b^m) worst case, where m is the maximum depth. With a `seen` set it
        is O(V + E) over the cells: each cell is expanded at most once.
Space : O(V) here, because we remember the parents of every cell. The
        "textbook" DFS needs only O(depth), but then you cannot rebuild the
        path afterwards - which this project must do.

Complete?  Yes, on a finite maze: it is graph search with a seen set, so it
           cannot loop forever.
Optimal?   NO. DFS returns the first path it stumbles on, which can be much
           longer than the shortest one. The comparison table shows it.

شرح بالعربي
-----------
DFS بتمشي في ممر واحد لآخره، ولو الطريق سدّت ترجع للتقاطع اللي قبله وتجرب
ممر تاني. بنستخدم ستاك (Stack): آخر واحد دخل هو أول واحد يطلع. بسيطة وسريعة
ومابتحتاجش ذاكرة كبيرة، لكن مسارها مش مضمون إنه الأقصر.

أسئلة متوقعة في المناقشة
-----------------------
1) ليه DFS مش مثالية؟
   لأنها بترجع أول مسار توصل بيه، مش بتقارن بين المسارات. في متاهة فيها
   أكتر من طريق، ممكن ترجع مسار أطول بكتير من الأقصر.
2) ليه بنقول عليها كاملة؟
   على متاهة محدودة ومع مجموعة "تمت الزيارة" مافيش دورة لا نهائية، فلو في
   طريق هتلاقيه.
3) امتى DFS أحسن من BFS؟
   لما الذاكرة هي المشكلة (بتاخد عمق المسار بس مش حلقة كاملة)، ولما عايزين
   أي حل بسرعة من غير شرط إنه يكون الأقصر.
"""

from __future__ import annotations

import time
from typing import List, Optional, Tuple

from maze import Maze, get_children, reconstruct_path
from result import SearchResult

NAME = "DFS"


def solve(maze: Maze, start: Optional[Tuple[int, int]] = None,
          goal: Optional[Tuple[int, int]] = None,
          record_explored: bool = True) -> SearchResult:
    """Depth-first search from `start` to `goal` (defaults: the maze's own)."""
    start = maze.start if start is None else start
    goal = maze.goal if goal is None else goal

    started = time.perf_counter()

    # The frontier: a stack. The LAST cell added is the first one expanded,
    # which is what sends the search deep instead of wide.
    frontier = [start]
    parents = {start: None}
    seen = {start}
    explored: List[Tuple[int, int]] = []
    nodes_expanded = 0

    while frontier:
        state = frontier.pop()              # take the NEWEST cell (LIFO)
        nodes_expanded += 1
        if record_explored:
            explored.append(state)

        if state == goal:                   # first arrival, not the shortest
            path = reconstruct_path(parents, start, goal)
            return SearchResult.finished(NAME, path, nodes_expanded,
                                         time.perf_counter() - started, explored)

        # Reversed so that the FIRST legal move (up) is expanded first:
        # pushing in reverse puts 'up' on top of the stack.
        for child, _cost, _action in reversed(get_children(maze, state)):
            if child not in seen:
                seen.add(child)
                parents[child] = state
                frontier.append(child)

    return SearchResult.finished(NAME, None, nodes_expanded,
                                 time.perf_counter() - started, explored)
