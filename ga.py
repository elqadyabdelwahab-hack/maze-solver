#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ga.py - Genetic Algorithm for the maze
======================================

OWNER: one team member (the assignment allows two people to share this one).

The idea in one line
--------------------
Keep a population of candidate paths. Score each one by how close it gets to
the goal. Let the best ones breed (crossover) and let a few genes change
randomly (mutation). Repeat for many generations. The best path improves and,
with luck, reaches the goal.

Data structure
--------------
A list of individuals. Each individual (chromosome) is a list of moves, one
gene per step, where a gene is a number 0..3 meaning "I would like to go
U / D / L / R". Nothing else: no queue, no heap, no set of visited cells. That
is what makes GA so different from the four search algorithms in this project.

How a chromosome becomes a path (the decoder)
---------------------------------------------
Start at S. For each gene in order: try the wanted direction; if that cell is
a wall, try turning right, then left, then backwards. Among the legal ones,
take a cell this path has not used yet if there is one, so an individual never
wanders back over its own steps unless it is completely surrounded. If all
four directions are walls, stop. This "repair" step means every chromosome
decodes to a legal path, so the population never wastes effort on impossible
moves. The decoder is deterministic: same genes, same path. The no-repeating
rule is what makes the GA reliable on these mazes: without it the same
settings failed on two of the four mazes (see the README).

Fitness (the score)
-------------------
  reached the goal   ->  1000 - (length of the path)     the shorter the better
  did not reach it   ->  - (Manhattan distance to the goal) - 0.01 * length
So any path that reaches the goal scores far above any path that does not, and
among those that do, the shortest wins.

The loop
--------
1. Build the first population: half of it from random walks that lean towards
   the goal, half from completely random moves.
2. Score everybody.
3. Copy the best few unchanged into the next generation (elitism) so the best
   result is never lost.
4. Fill the rest by tournament selection (pick 3 at random, the best one wins),
   single-point crossover, and gene-by-gene mutation.
5. If the best score has not improved for `stagnation_limit` generations,
   replace the worst quarter of the population with fresh random individuals,
   so the search does not get stuck in one family of paths.
6. Stop after `generations`, or earlier when the best score has been stable
   for `patience` generations.

Is it complete / optimal?
-------------------------
Neither. GA is a stochastic (random) method: it gives no guarantee of finding a
path, and it never guarantees the shortest one. With the settings below it
finds a path on all four built-in mazes (see the README for the numbers), but
that is an empirical result, not a proof. This is the honest answer to give in
the discussion: "GA is a heuristic, we tuned it until it worked on our mazes,
and we keep the seed fixed so the result is repeatable".

Settings used (see the defaults of solve())
-------------------------------------------
  population       120 individuals
  generations      200 (early stop when stable)
  chromosome       2 * (rows + cols) moves
  mutation rate    0.15 per gene
  crossover        0.85 single-point
  tournament       3
  elitism          4 individuals
  seed             12345  (fixed, so every run is identical)

شرح بالعربي
-----------
الخوارزمية الجينية بتحاكي التطور: عندنا "مجموعة" من المسارات المقترحة
(كروموسوم = سلسلة حركات). بنقيّم كل واحد برقم (اللياقة) بيعتمد على قربه من
الهدف وطول مساره. بعدين بنخلّي الأحسن يتزاوج (Crossover) وبنغيّر حركات
عشوائية (Mutation)، وبنكرر لمئات الأجيال، وأحسن مسار بيتحسن تدريجيًا.
مش مضمونة: ممكن ما توصلش للهدف، ومش مضمونة إنها تجيب أقصر مسار. عشان كده
ثبّتنا البذرة (seed) وضبطنا الإعدادات لحد ما نجحت على المتاهات الأربعة.

أسئلة متوقعة في المناقشة
-----------------------
1) إزاي المسار بيتمثّل؟ وليه مش زي الخوارزميات التانية؟
   كروموسوم = سلسلة حركات (U/D/L/R). مافيش طابور ولا مجموعة "تمت الزيارة"،
   كل الفكرة إننا بنجرّب مجموعة حلول وبنحسّنها بالاختيار والتزاوج والطفرة.
2) ليه GA مش مضمونة إنها تلاقي الحل؟
   لأنها بحث عشوائي موجّه، مش استنفاد منظم. ممكن تقع في منطقة وحشة من فضاء
   الحلول. عشان كده بنعمل Elitism وبنعيد توليد جزء من المجموعة لو توقف
   التحسن، وبنعمل أكتر من تشغيل ببذور مختلفة.
3) إمتى GA تتفوق؟
   لما فضاء الحلول كبير جدًا أو التقييم سهل والتقييدات كتير؛ هنا التكلفة
   (عدد التقييمات) أكبر بكتير من A*، فمش عملية لمتاهة بسيطة زي دي.
"""

from __future__ import annotations

import random
import time
from typing import Dict, List, Optional, Sequence, Tuple

from maze import MOVES, Maze, manhattan
from result import SearchResult

NAME = "GA"

State = Tuple[int, int]

# Default settings. They are arguments of solve() so they can be changed and
# explained one by one in the discussion.
DEFAULT_POPULATION = 120
DEFAULT_GENERATIONS = 200
DEFAULT_MUTATION_RATE = 0.15
DEFAULT_CROSSOVER_RATE = 0.85
DEFAULT_TOURNAMENT = 3
DEFAULT_ELITE = 4
DEFAULT_SEED = 12345
DEFAULT_WALK_SHARE = 0.5        # share of generation 0 built from random walks
DEFAULT_STAGNATION = 40         # generations without improvement -> restart
DEFAULT_PATIENCE = 60           # stop after this many stable generations


# ---------------------------------------------------------------------------
# Helpers: the move table and the decoder
# ---------------------------------------------------------------------------
def _move_table(maze: Maze) -> Dict[State, List[Optional[State]]]:
    """For every free cell: the four neighbours in move order (U, D, L, R).

    A neighbour is None when it is a wall or outside the maze. Built once per
    solve() so the decoder does not have to check walls millions of times.
    """
    table: Dict[State, List[Optional[State]]] = {}
    for row in range(maze.rows):
        for col in range(maze.cols):
            if maze.is_wall(row, col):
                continue
            slots: List[Optional[State]] = []
            for d_row, d_col, _action in MOVES:
                nr, nc = row + d_row, col + d_col
                if maze.in_bounds(nr, nc) and not maze.is_wall(nr, nc):
                    slots.append((nr, nc))
                else:
                    slots.append(None)
            table[(row, col)] = slots
    return table


def _decode(genes: Sequence[int], start: State, goal: State,
            table: Dict[State, List[Optional[State]]]) -> List[State]:
    """Turn a chromosome into a real path.

    Try the wanted direction first, then turn right, left, and finally back.
    The "repair" keeps every path legal, which is why a GA individual is never
    wasted on a move into a wall.
    """
    state = start
    path = [state]
    visited = {start}
    for gene in genes:
        if state == goal:
            break
        slots = table.get(state)
        if slots is None:
            break
        moved = False
        # Try the wanted direction first, then turn right, left, back. Among
        # the legal ones, prefer a cell this path has not used yet: a path that
        # never repeats a cell is a better guess at a real solution.
        chosen = None
        for turn in (0, 1, 3, 2):
            nxt = slots[(gene + turn) % 4]
            if nxt is None:
                continue
            if nxt not in visited:
                chosen = nxt
                break
            if chosen is None:
                chosen = nxt               # legal but already used: fallback
        if chosen is None:
            break                          # completely boxed in
        state = chosen
        path.append(state)
        visited.add(state)
    return path


def _fitness(path: List[State], goal: State) -> float:
    """Higher is better. Reaching the goal is worth far more than being close."""
    if path[-1] == goal:
        return 1000.0 - len(path)              # shorter path -> higher score
    return -float(manhattan(path[-1], goal)) - 0.01 * len(path)


def _random_walk_genes(rng: random.Random, start: State, goal: State,
                       table: Dict[State, List[Optional[State]]],
                       length: int, bias: float = 0.8) -> List[int]:
    """A random walk that leans towards the goal, written down as genes.

    With probability `bias` the walk takes the legal move that reduces the
    Manhattan distance to the goal; otherwise it moves at random. Such a walk
    often reaches the goal, which gives the first generation a head start.
    """
    state = start
    genes: List[int] = []
    for _ in range(length):
        if state == goal:
            break
        slots = table[state]
        options = [(idx, nxt) for idx, nxt in enumerate(slots) if nxt is not None]
        if not options:
            break
        if rng.random() < bias:
            best = min(manhattan(nxt, goal) for _idx, nxt in options)
            options = [opt for opt in options if manhattan(opt[1], goal) == best]
        idx, nxt = options[rng.randrange(len(options))]
        genes.append(idx)
        state = nxt
    while len(genes) < length:                 # pad so all chromosomes match
        genes.append(rng.randrange(4))
    return genes


def _tournament(population: List[List[int]], scores: List[float],
                rng: random.Random, size: int) -> List[int]:
    """Pick `size` individuals at random; the one with the best score wins."""
    best_index = rng.randrange(len(population))
    for _ in range(size - 1):
        index = rng.randrange(len(population))
        if scores[index] > scores[best_index]:
            best_index = index
    return population[best_index]


def _crossover(parent_a: List[int], parent_b: List[int],
               rng: random.Random) -> List[int]:
    """Single-point crossover: take the head of one parent and the tail of the other."""
    if len(parent_a) < 2:
        return list(parent_a)
    point = rng.randrange(1, len(parent_a))
    return parent_a[:point] + parent_b[point:]


def _mutate(genes: List[int], rate: float, rng: random.Random) -> List[int]:
    """Change each gene to a random direction with probability `rate`."""
    child = list(genes)
    for i in range(len(child)):
        if rng.random() < rate:
            child[i] = rng.randrange(4)
    return child


# ---------------------------------------------------------------------------
# The public interface, identical to the other four algorithm files
# ---------------------------------------------------------------------------
def solve(maze: Maze, start: Optional[State] = None,
          goal: Optional[State] = None, record_explored: bool = True,
          population_size: int = DEFAULT_POPULATION,
          generations: int = DEFAULT_GENERATIONS,
          mutation_rate: float = DEFAULT_MUTATION_RATE,
          crossover_rate: float = DEFAULT_CROSSOVER_RATE,
          tournament_size: int = DEFAULT_TOURNAMENT,
          elite_count: int = DEFAULT_ELITE,
          seed: int = DEFAULT_SEED,
          walk_share: float = DEFAULT_WALK_SHARE,
          stagnation_limit: int = DEFAULT_STAGNATION,
          patience: int = DEFAULT_PATIENCE,
          chromosome_length: Optional[int] = None) -> SearchResult:
    """Evolve a population of paths and return the best one found."""
    start = maze.start if start is None else start
    goal = maze.goal if goal is None else goal
    if chromosome_length is None:
        chromosome_length = 2 * (maze.rows + maze.cols)

    started = time.perf_counter()
    rng = random.Random(seed)
    table = _move_table(maze)

    # -- 1. first population ----------------------------------------------
    population: List[List[int]] = []
    walk_count = int(population_size * walk_share)
    for _ in range(walk_count):
        population.append(_random_walk_genes(rng, start, goal, table,
                                             chromosome_length))
    while len(population) < population_size:
        population.append([rng.randrange(4) for _ in range(chromosome_length)])

    evaluations = 0                 # every individual scored counts as work
    best_genes: List[int] = population[0]
    best_score = float("-inf")
    best_path: List[State] = [start]
    stable = 0
    generations_run = 0
    touched: List[State] = []       # for the GUI animation
    touched_seen = set()

    for generation in range(generations):
        generations_run = generation + 1

        # -- 2. score everybody -------------------------------------------
        paths = [_decode(genes, start, goal, table) for genes in population]
        scores = [_fitness(path, goal) for path in paths]
        evaluations += len(population)

        top = max(range(len(scores)), key=scores.__getitem__)
        if scores[top] > best_score:
            best_score = scores[top]
            best_genes = list(population[top])
            best_path = paths[top]
            stable = 0
        else:
            stable += 1

        if record_explored:
            for cell in paths[top]:         # what the best one walked through
                if cell not in touched_seen:
                    touched_seen.add(cell)
                    touched.append(cell)

        # -- stop when a path is found and the score stopped improving ----
        if best_path[-1] == goal and stable >= patience:
            break

        # -- 3./4. build the next generation ------------------------------
        order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        next_population = [list(population[i]) for i in order[:elite_count]]

        while len(next_population) < population_size:
            parent_a = _tournament(population, scores, rng, tournament_size)
            if rng.random() < crossover_rate:
                parent_b = _tournament(population, scores, rng, tournament_size)
                child = _crossover(parent_a, parent_b, rng)
            else:
                child = list(parent_a)
            next_population.append(_mutate(child, mutation_rate, rng))

        # -- 5. stuck? bring in fresh blood -------------------------------
        if stable >= stagnation_limit and stable % stagnation_limit == 0:
            replace = max(1, population_size // 4)
            for i in range(population_size - replace, population_size):
                if rng.random() < walk_share:
                    next_population[i] = _random_walk_genes(
                        rng, start, goal, table, chromosome_length)
                else:
                    next_population[i] = [rng.randrange(4)
                                          for _ in range(chromosome_length)]

        population = next_population

    # The very last population may hold a better individual than the best we
    # recorded, so score it once more before returning.
    final_paths = [_decode(genes, start, goal, table) for genes in population]
    final_scores = [_fitness(path, goal) for path in final_paths]
    evaluations += len(population)
    top = max(range(len(final_scores)), key=final_scores.__getitem__)
    if final_scores[top] > best_score:
        best_score = final_scores[top]
        best_path = final_paths[top]

    found_path = best_path if best_path and best_path[-1] == goal else None

    return SearchResult.finished(
        NAME, found_path, evaluations, time.perf_counter() - started, touched,
        extra={
            "generations": generations_run,
            "population": population_size,
            "best_fitness": round(best_score, 2),
            "seed": seed,
            "chromosome_length": chromosome_length,
            "mutation_rate": mutation_rate,
            "note": "nodes_expanded counts individuals scored, not cells",
        })
