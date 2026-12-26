#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gui.py - the window (the bonus part of the assignment).
=======================================================

OWNER: the team member who takes the GUI instead of an algorithm.

It uses tkinter, which comes with Python, so there is nothing to install.
The window shows:

  * the maze, drawn as a grid of cells;
  * the cells each algorithm expanded, in the order it expanded them
    (animated), and then the path it found;
  * a menu to choose the maze and the algorithm (the same five names);
  * the numbers of the run, and a small table comparing all five.

Run it with:
    python main.py --gui
    python main.py --gui --maze medium --algo DFS --animate
    python main.py --gui --demo          (all five, one after another)

شرح بالعربي
-----------
الواجهة بتستخدم tkinter الموجود مع بايثون، فمش محتاجة أي تثبيت. بتعرض
المتاهة، وبتلوّن الخلايا اللي كل خوارزمية وسّعتها بالترتيب (أنيميشن)، وبعدين
بترسم المسار النهائي. من القائمة بتختار المتاهة والخوارزمية من الخمسة،
وفي لوحة على اليمين بتشوف الأرقام وجدول مقارنة بسيط.
"""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk
from typing import Dict, List, Optional

import maze as maze_lib
from main import ALGORITHM_ORDER, run_all, run_one
from result import SearchResult

# ---------------------------------------------------------------------------
# Colours: one place, so the whole window stays consistent
# ---------------------------------------------------------------------------
BG = "#eef1f6"            # window background
PANEL = "#ffffff"         # side panel
INK = "#1f2933"           # main text
MUTED = "#6b7a8f"         # secondary text
WALL = "#33415c"          # walls of the maze
FREE = "#fbfcfe"          # free cells
GRID = "#dde3ec"          # thin lines between cells
START = "#1f9d55"         # start cell
GOAL = "#d64545"          # goal cell
EXPLORED = "#a9c9e8"      # cells the algorithm expanded
PATH = "#f5a623"          # the final path
PATH_EDGE = "#c47d00"

CANVAS_MAX = 660          # the maze is drawn inside this square
PANEL_WIDTH = 400         # width of the right-hand information panel


class MazeWindow(tk.Tk):
    """The whole application window."""

    def __init__(self, maze_name: str = maze_lib.MAIN_MAZE,
                 algorithm: str = "A*", animate: bool = False):
        super().__init__()

        self.title("Maze Solver  -  BFS / DFS / UCS / A* / GA")
        self.configure(bg=BG)
        self.minsize(900, 720)

        # State
        self.maze = maze_lib.get_builtin(maze_name)
        self.algorithm = tk.StringVar(value=algorithm)
        self.maze_choice = tk.StringVar(value=maze_name)
        self.animate_var = tk.BooleanVar(value=animate)
        self.speed_var = tk.IntVar(value=6)      # milliseconds between frames
        self.results: Dict[str, SearchResult] = {}
        self.cell_px = 20
        self.cell_items: Dict[tuple, int] = {}
        self._animation_job: Optional[str] = None
        self._path_job: Optional[str] = None

        self._build_fonts()
        self._build_menu()
        self._build_layout()

        # Start by solving the maze with all five so the table is complete,
        # then show (and animate) the chosen one.
        self.after(120, lambda: self.startup(algorithm, animate))

    # -- look ------------------------------------------------------------
    def _build_fonts(self) -> None:
        base = tkfont.nametofont("TkDefaultFont")
        base.configure(size=10)
        self.font_title = tkfont.Font(family=base.cget("family"), size=15,
                                      weight="bold")
        self.font_head = tkfont.Font(family=base.cget("family"), size=10,
                                     weight="bold")
        self.font_small = tkfont.Font(family=base.cget("family"), size=9)

    # -- menu bar ---------------------------------------------------------
    def _build_menu(self) -> None:
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="New random maze (25 x 25)",
                              command=lambda: self.load_random(25))
        file_menu.add_separator()
        file_menu.add_command(label="Quit", command=self.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        maze_menu = tk.Menu(menubar, tearoff=0)
        for name in maze_lib.maze_names():
            maze_menu.add_radiobutton(
                label="%s  (%d x %d)" % (name,
                                         maze_lib.get_builtin(name).rows,
                                         maze_lib.get_builtin(name).cols),
                value=name, variable=self.maze_choice,
                command=lambda n=name: self.load_maze(n))
        menubar.add_cascade(label="Maze", menu=maze_menu)

        algo_menu = tk.Menu(menubar, tearoff=0)
        for name in ALGORITHM_ORDER:
            algo_menu.add_radiobutton(label=name, value=name,
                                      variable=self.algorithm,
                                      command=self.solve_current)
        menubar.add_cascade(label="Algorithm", menu=algo_menu)

        run_menu = tk.Menu(menubar, tearoff=0)
        run_menu.add_command(label="Solve the chosen algorithm",
                             command=self.solve_current)
        run_menu.add_command(label="Compare all five", command=self.compare_all)
        run_menu.add_command(label="Run the demo (all five, animated)",
                             command=self.run_demo)
        menubar.add_cascade(label="Run", menu=run_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.config(menu=menubar)

    # -- widgets ----------------------------------------------------------
    def _build_layout(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=INK)
        style.configure("Panel.TLabel", background=PANEL, foreground=INK)
        style.configure("Muted.TLabel", background=PANEL, foreground=MUTED,
                        font=self.font_small)
        style.configure("Head.TLabel", background=PANEL, foreground=INK,
                        font=self.font_head)
        style.configure("Title.TLabel", background=BG, foreground=INK,
                        font=self.font_title)
        style.configure("TButton", padding=(10, 6))
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL,
                        rowheight=22, font=self.font_small)
        style.configure("Treeview.Heading", font=self.font_small)

        # ---- top bar
        top = ttk.Frame(self, padding=(14, 10, 14, 6))
        top.pack(side="top", fill="x")

        ttk.Label(top, text="Maze Solver", style="Title.TLabel").pack(side="left")
        ttk.Label(top, text="   BFS  ·  DFS  ·  UCS  ·  A*  ·  GA",
                  style="TLabel", foreground=MUTED).pack(side="left")

        ttk.Label(top, text="Algorithm").pack(side="left", padx=(24, 6))
        algo_box = ttk.Combobox(top, textvariable=self.algorithm, width=6,
                                state="readonly", values=ALGORITHM_ORDER)
        algo_box.pack(side="left")
        algo_box.bind("<<ComboboxSelected>>", lambda _e: self.solve_current())

        ttk.Label(top, text="Maze").pack(side="left", padx=(18, 6))
        maze_box = ttk.Combobox(top, textvariable=self.maze_choice, width=8,
                                state="readonly", values=maze_lib.maze_names())
        maze_box.pack(side="left")
        maze_box.bind("<<ComboboxSelected>>",
                      lambda _e: self.load_maze(self.maze_choice.get()))

        ttk.Checkbutton(top, text="Animate", variable=self.animate_var).pack(
            side="left", padx=(18, 8))
        ttk.Button(top, text="Solve", command=self.solve_current).pack(side="left")
        ttk.Button(top, text="Compare all five",
                   command=self.compare_all).pack(side="left", padx=(8, 0))

        # ---- main area: canvas on the left, panel on the right
        body = ttk.Frame(self, padding=(14, 4, 14, 6))
        body.pack(side="top", fill="both", expand=True)

        canvas_holder = tk.Frame(body, bg="#ffffff", highlightthickness=1,
                                 highlightbackground="#c9d2e0")
        canvas_holder.pack(side="left", fill="none")

        self.canvas = tk.Canvas(canvas_holder, bg=FREE, highlightthickness=0,
                                width=CANVAS_MAX, height=CANVAS_MAX)
        self.canvas.pack(padx=10, pady=10)

        panel = ttk.Frame(body, style="Panel.TFrame", padding=(14, 12))
        panel.pack(side="left", fill="y", padx=(12, 0))
        panel.pack_propagate(False)
        panel.configure(width=PANEL_WIDTH)

        ttk.Label(panel, text="Result", style="Head.TLabel").pack(anchor="w")
        self.stats_text = tk.StringVar(value="-")
        self.stats_label = ttk.Label(panel, textvariable=self.stats_text,
                                     style="Panel.TLabel", justify="left",
                                     font=self.font_small)
        self.stats_label.pack(anchor="w", pady=(6, 12))

        ttk.Label(panel, text="Comparison on this maze", style="Head.TLabel").pack(
            anchor="w")
        columns = ("algo", "found", "length", "cost", "expanded", "time")
        self.table = ttk.Treeview(panel, columns=columns, show="headings",
                                  height=6)
        headings = {"algo": ("Algo", 56), "found": ("Path?", 50),
                    "length": ("Length", 56), "cost": ("Cost", 46),
                    "expanded": ("Expanded", 72), "time": ("Time", 66)}
        for key, (label, width) in headings.items():
            self.table.heading(key, text=label)
            self.table.column(key, width=width, anchor="center")
        self.table.pack(anchor="w", pady=(6, 4), fill="x")
        self.table.bind("<<TreeviewSelect>>", self._on_row_selected)

        ttk.Label(panel, text="Expanded = cells taken out of the frontier.\n"
                              "GA counts individuals scored, not cells.",
                  style="Muted.TLabel", wraplength=360, justify="left").pack(
            anchor="w", pady=(0, 14))

        ttk.Label(panel, text="Legend", style="Head.TLabel").pack(anchor="w")
        legend = ttk.Frame(panel, style="Panel.TFrame")
        legend.pack(anchor="w", pady=(6, 0))
        for colour, text in ((START, "start"), (GOAL, "goal"),
                             (EXPLORED, "expanded"), (PATH, "path"),
                             (WALL, "wall")):
            row = ttk.Frame(legend, style="Panel.TFrame")
            row.pack(anchor="w", pady=1)
            swatch = tk.Frame(row, bg=colour, width=14, height=14,
                              highlightthickness=1, highlightbackground="#b9c3d1")
            swatch.pack(side="left")
            swatch.pack_propagate(False)
            ttk.Label(row, text="  " + text, style="Muted.TLabel").pack(side="left")

        # ---- status bar
        self.status = tk.StringVar(value="Ready.")
        status_bar = tk.Label(self, textvariable=self.status, anchor="w",
                              bg="#dfe5ef", fg=INK, padx=12, pady=6,
                              font=self.font_small)
        status_bar.pack(side="bottom", fill="x")

    # -- drawing ----------------------------------------------------------
    def draw_maze(self) -> None:
        """Draw the grid: walls, free cells, start and goal."""
        self._cancel_animation()
        self.canvas.delete("all")
        self.cell_items.clear()

        rows, cols = self.maze.rows, self.maze.cols
        self.cell_px = max(10, min(28, CANVAS_MAX // max(rows, cols)))
        cell = self.cell_px
        width, height = cols * cell, rows * cell
        self.canvas.configure(width=width, height=height)

        for r in range(rows):
            for c in range(cols):
                x0, y0 = c * cell, r * cell
                x1, y1 = x0 + cell, y0 + cell
                if self.maze.is_wall(r, c):
                    fill = WALL
                elif (r, c) == self.maze.start:
                    fill = START
                elif (r, c) == self.maze.goal:
                    fill = GOAL
                else:
                    fill = FREE
                outline = GRID if cell >= 14 else ""
                self.cell_items[(r, c)] = self.canvas.create_rectangle(
                    x0, y0, x1, y1, fill=fill, outline=outline)

        # S and G letters, only when the cells are big enough to read them
        if cell >= 16:
            for cell_pos, letter in ((self.maze.start, "S"), (self.maze.goal, "G")):
                r, c = cell_pos
                self.canvas.create_text(c * cell + cell / 2, r * cell + cell / 2,
                                        text=letter, fill="white",
                                        font=("TkDefaultFont", max(7, cell // 2),
                                              "bold"))

    def paint_cell(self, cell_pos, colour: str) -> None:
        item = self.cell_items.get(cell_pos)
        if item is not None:
            self.canvas.itemconfigure(item, fill=colour)

    def draw_path(self, path: List[tuple]) -> None:
        """Fill the path cells and draw a line through their centres."""
        cell = self.cell_px
        for cell_pos in path:
            if cell_pos not in (self.maze.start, self.maze.goal):
                self.paint_cell(cell_pos, PATH)
        if len(path) > 1:
            points = []
            for r, c in path:
                points.extend((c * cell + cell / 2, r * cell + cell / 2))
            self.canvas.create_line(*points, fill=PATH_EDGE, width=2,
                                    smooth=False, arrow=tk.LAST,
                                    arrowshape=(6, 8, 3))

    # -- animation --------------------------------------------------------
    def _cancel_animation(self) -> None:
        for job in (self._animation_job, self._path_job):
            if job is not None:
                try:
                    self.after_cancel(job)
                except tk.TclError:
                    pass
        self._animation_job = None
        self._path_job = None

    def animate_result(self, result: SearchResult, done=None) -> None:
        """Colour the expanded cells one batch at a time, then draw the path."""
        self._cancel_animation()
        explored = list(result.explored)
        delay = max(1, self.speed_var.get())
        batch = max(1, len(explored) // 60)      # keep the whole thing quick

        def step(index: int = 0) -> None:
            if index >= len(explored):
                self._animation_job = None
                self._finish_animation(result, done)
                return
            for cell_pos in explored[index:index + batch]:
                if cell_pos not in (self.maze.start, self.maze.goal):
                    self.paint_cell(cell_pos, EXPLORED)
            self._animation_job = self.after(delay, step, index + batch)

        step(0)

    def _finish_animation(self, result: SearchResult, done=None) -> None:
        if result.found and result.path:
            self.draw_path(result.path)
        self.status.set(self.describe(result))
        if done is not None:
            done()

    # -- running the algorithms -------------------------------------------
    def describe(self, result: SearchResult) -> str:
        if not result.found:
            return "%s: no path found (expanded %d cells, %.1f ms)" % (
                result.algorithm, result.nodes_expanded,
                result.time_taken * 1000.0)
        text = ("%s: path of %d cells (cost %d) in %.1f ms, %d states expanded"
                % (result.algorithm, result.path_length, result.path_cost,
                   result.time_taken * 1000.0, result.nodes_expanded))
        if "generations" in result.extra:
            text += "  [%d generations]" % result.extra["generations"]
        return text

    def show_stats(self, result: SearchResult) -> None:
        lines = [
            "Algorithm      : %s" % result.algorithm,
            "Path found     : %s" % ("yes" if result.found else "NO"),
            ("Path length    : %d cells" % result.path_length) if result.found
            else "Path length    : -",
            ("Path cost      : %d" % result.path_cost) if result.found
            else "Path cost      : -",
            "Nodes expanded : %d" % result.nodes_expanded,
            "Time           : %.1f ms" % (result.time_taken * 1000.0),
        ]
        if "generations" in result.extra:
            lines.append("Generations    : %d" % result.extra["generations"])
            lines.append("Population     : %d" % result.extra["population"])
        self.stats_text.set("\n".join(lines))

    def fill_table(self) -> None:
        for item in self.table.get_children():
            self.table.delete(item)
        for name in ALGORITHM_ORDER:
            result = self.results.get(name)
            if result is None:
                continue
            self.table.insert("", "end", iid=name, values=(
                name,
                "yes" if result.found else "no",
                result.path_length if result.found else "-",
                int(result.path_cost) if result.found else "-",
                result.nodes_expanded,
                "%.1f ms" % (result.time_taken * 1000.0)))

    def solve_current(self) -> None:
        """Run the chosen algorithm on the current maze and show it."""
        name = self.algorithm.get()
        self.status.set("Running %s ..." % name)
        self.update_idletasks()
        result = run_one(name, self.maze)
        self.results[name] = result
        self.fill_table()
        self.show_stats(result)
        self.draw_maze()
        if self.animate_var.get():
            self.animate_result(result)
        else:
            for cell_pos in result.explored:
                if cell_pos not in (self.maze.start, self.maze.goal):
                    self.paint_cell(cell_pos, EXPLORED)
            if result.found and result.path:
                self.draw_path(result.path)
            self.status.set(self.describe(result))

    def compare_all(self) -> None:
        """Run all five, fill the table, and draw the chosen one."""
        self.status.set("Running all five algorithms ...")
        self.update_idletasks()
        self.results = {r.algorithm: r for r in run_all(self.maze)}
        self.fill_table()
        self.draw_maze()
        chosen = self.results.get(self.algorithm.get())
        if chosen is not None:
            self.show_stats(chosen)
            for cell_pos in chosen.explored:
                if cell_pos not in (self.maze.start, self.maze.goal):
                    self.paint_cell(cell_pos, EXPLORED)
            if chosen.found and chosen.path:
                self.draw_path(chosen.path)
            self.status.set(self.describe(chosen))

    def startup(self, algorithm: str, animate: bool) -> None:
        """Solve with everybody once, then animate the one that was asked for."""
        self.algorithm.set(algorithm)
        self.compare_all()
        if animate:
            self.solve_current()

    def load_maze(self, name: str) -> None:
        self.maze = maze_lib.get_builtin(name)
        self.maze_choice.set(name)
        self.results = {}
        self.compare_all()

    def load_random(self, size: int) -> None:
        self.maze = maze_lib.generate_maze(size, size)
        self.maze_choice.set("")
        self.results = {}
        self.compare_all()

    def run_demo(self) -> None:
        """Show the five algorithms one after another - good for the defense."""
        self.results = {r.algorithm: r for r in run_all(self.maze)}
        self.fill_table()
        names = list(ALGORITHM_ORDER)

        def show_next(index: int = 0) -> None:
            if index >= len(names):
                self.status.set("Demo finished.")
                return
            name = names[index]
            self.algorithm.set(name)
            result = self.results[name]
            self.show_stats(result)
            self.draw_maze()
            self.animate_result(result, done=lambda: self.after(
                900, show_next, index + 1))

        show_next(0)

    # -- misc -------------------------------------------------------------
    def _on_row_selected(self, _event=None) -> None:
        selection = self.table.selection()
        if not selection:
            return
        name = selection[0]
        result = self.results.get(name)
        if result is None:
            return
        self.algorithm.set(name)
        self.show_stats(result)
        self.draw_maze()
        for cell_pos in result.explored:
            if cell_pos not in (self.maze.start, self.maze.goal):
                self.paint_cell(cell_pos, EXPLORED)
        if result.found and result.path:
            self.draw_path(result.path)
        self.status.set(self.describe(result))

    def show_about(self) -> None:
        from tkinter import messagebox
        messagebox.showinfo(
            "About",
            "Maze solver with five algorithms:\n\n"
            "  BFS  - breadth first, a queue, shortest path\n"
            "  DFS  - depth first, a stack, fast but not shortest\n"
            "  UCS  - uniform cost, a priority queue by cost\n"
            "  A*   - UCS + Manhattan heuristic, shortest and fastest\n"
            "  GA   - genetic algorithm, evolution of a population of paths\n\n"
            "Built with the Python standard library only (tkinter).")


def run(maze_name: str = maze_lib.MAIN_MAZE, algorithm: str = "A*",
        animate: bool = False, demo: bool = False) -> int:
    """Open the window. Called by main.py --gui."""
    window = MazeWindow(maze_name=maze_name, algorithm=algorithm,
                        animate=animate)
    if demo:
        window.after(600, window.run_demo)
    window.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
