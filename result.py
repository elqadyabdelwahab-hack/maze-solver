#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
result.py - the one object every algorithm returns.
===================================================

Not owned by anyone in particular: it is the shared "score card" so that the
five algorithm files can be compared in the same table.

لماذا هذا الملف موجود؟ عشان الخمس خوارزميات ترجع نفس الشكل من النتيجة،
فنقدر نحطهم في جدول واحد ونقارن. كل خوارزمية ترجع كائن SearchResult فيه:
المسار، طوله، تكلفته، عدد العقد اللي اتوسّعت، والزمن.

Every algorithm exposes the same function:

    solve(maze, start=None, goal=None, record_explored=True) -> SearchResult

so main.py and the GUI can call all five in exactly the same way.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class SearchResult:
    """What one algorithm found, and what it cost to find it."""

    algorithm: str
    found: bool
    path: Optional[List[Tuple[int, int]]]
    path_length: int
    path_cost: float
    nodes_expanded: int
    time_taken: float
    explored: List[Tuple[int, int]] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def finished(cls, algorithm: str, path: Optional[List[Tuple[int, int]]],
                 nodes_expanded: int, time_taken: float,
                 explored: Optional[List[Tuple[int, int]]] = None,
                 extra: Optional[Dict[str, Any]] = None) -> "SearchResult":
        """Build the result. Step cost is 1 everywhere, so cost = length - 1."""
        found = path is not None and len(path) > 0
        length = len(path) if found else 0
        return cls(
            algorithm=algorithm,
            found=found,
            path=path,
            path_length=length,
            path_cost=float(length - 1) if found else 0.0,
            nodes_expanded=nodes_expanded,
            time_taken=time_taken,
            explored=explored if explored is not None else [],
            extra=extra if extra is not None else {},
        )

    def row(self) -> Tuple[str, str, str, str, str, str]:
        """The values printed in the comparison table, as strings."""
        return (
            self.algorithm,
            "yes" if self.found else "no",
            str(self.path_length) if self.found else "-",
            ("%d" % self.path_cost) if self.found else "-",
            str(self.nodes_expanded),
            "%.1f ms" % (self.time_taken * 1000.0),
        )

    def moves(self) -> str:
        """The path as a string of moves, e.g. 'DDRRUR...' - handy for a demo."""
        if not self.path:
            return ""
        letters = []
        for (r1, c1), (r2, c2) in zip(self.path, self.path[1:]):
            if r2 == r1 - 1:
                letters.append("U")
            elif r2 == r1 + 1:
                letters.append("D")
            elif c2 == c1 - 1:
                letters.append("L")
            else:
                letters.append("R")
        return "".join(letters)
