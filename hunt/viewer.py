"""Animated Tkinter window for comparing routes and search order."""

from __future__ import annotations

import math
import tkinter as tk
from collections import Counter
from collections.abc import Mapping
from tkinter import ttk

from hunt.map_style import (
    BORDER_COLOUR,
    LEGEND_ENTRIES,
    MUTED_TEXT_COLOUR,
    ROUTE_COLOUR,
    TEXT_COLOUR,
    get_cell_centre,
    get_cell_label,
    get_hex_corners,
    get_tile_colour,
)
from hunt.rules import State, get_energy_per_step, get_steps_per_cell
from hunt.search import SearchResult
from hunt.text_output import format_number
from hunt.world import Cell, World

HEX_RADIUS = 48
MAP_MARGIN = 14
FRAMES_PER_MOVE = 12
FRAME_DELAY_MS = 45
SEARCH_FRAME_COUNT = 90
START_DELAY_MS = 600
VALUE_WIDTH = 22
EVENT_LINE_COUNT = 4
CURRENT_CELL_COLOUR = "#f97316"
LABEL_FONT = ("Segoe UI", 10, "bold")
NUMBER_FONT = ("Segoe UI", 9, "bold")
PANEL_FONT = ("Segoe UI", 10)
PANEL_TITLE_FONT = ("Segoe UI", 12, "bold")

ROUTE_VIEW = "Route"
SEARCH_VIEW = "Search order"
PANEL_FIELDS = (
    "Progress",
    "Energy per step",
    "Steps per cell",
    "Total energy",
    "Total steps",
    "Treasures",
    "States explored",
    "Last event",
)


class RouteViewer:
    """Play back a route move by move, or the order in which states were explored."""

    def __init__(self, root: tk.Tk, world: World, routes: Mapping[str, SearchResult]) -> None:
        self.root = root
        self.world = world
        self.routes = {name: result for name, result in routes.items() if result.is_solved}
        self.position = 0
        self.frame = 0
        self.is_playing = False
        self.scheduled_frame: str | None = None

        self.route_name = tk.StringVar(root, next(iter(self.routes)))
        self.view_name = tk.StringVar(root, ROUTE_VIEW)
        self.speed = tk.DoubleVar(root, 1.0)
        self.panel_values = {field: tk.StringVar(root) for field in PANEL_FIELDS}

        root.title("Treasure hunt")
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self._build_layout()
        self._draw_map()
        self.restart()

    @property
    def result(self) -> SearchResult:
        return self.routes[self.route_name.get()]

    @property
    def is_search_view(self) -> bool:
        return self.view_name.get() == SEARCH_VIEW

    @property
    def last_position(self) -> int:
        return self.result.explored_count if self.is_search_view else len(self.result.moves)

    def _build_layout(self) -> None:
        last_x, _ = get_cell_centre((self.world.column_count - 1, 0), HEX_RADIUS)
        _, last_y = get_cell_centre((0, self.world.row_count - 1), HEX_RADIUS)
        width = last_x + 2 * (HEX_RADIUS + MAP_MARGIN)
        height = last_y + math.sqrt(3) * HEX_RADIUS + 2 * MAP_MARGIN

        content = ttk.Frame(self.root, padding=12)
        content.grid()
        self.canvas = tk.Canvas(
            content, width=width, height=height, background="white", highlightthickness=0
        )
        self.canvas.grid(row=0, column=0, sticky="n")
        self._build_panel(content).grid(row=0, column=1, sticky="n", padx=(16, 4))
        self._build_controls(content).grid(row=1, column=0, columnspan=2, sticky="w", pady=(10, 0))

    def _build_panel(self, parent: ttk.Frame) -> ttk.Frame:
        panel = ttk.Frame(parent)
        ttk.Label(panel, text="Route", font=PANEL_TITLE_FONT).pack(anchor="w")
        route_picker = ttk.Combobox(
            panel,
            textvariable=self.route_name,
            values=list(self.routes),
            state="readonly",
            width=30,
        )
        route_picker.pack(anchor="w", pady=(4, 8))
        route_picker.bind("<<ComboboxSelected>>", lambda _event: self.restart())

        view_buttons = ttk.Frame(panel)
        view_buttons.pack(anchor="w", pady=(0, 10))
        for view in (ROUTE_VIEW, SEARCH_VIEW):
            ttk.Radiobutton(
                view_buttons, text=view, value=view, variable=self.view_name, command=self.restart
            ).pack(side="left", padx=(0, 12))

        fields = ttk.Frame(panel)
        fields.pack(anchor="w")
        for row, field in enumerate(PANEL_FIELDS):
            ttk.Label(fields, text=field, font=PANEL_FONT, foreground=MUTED_TEXT_COLOUR).grid(
                row=row, column=0, sticky="nw", pady=2
            )
            # A fixed size keeps the window still when the event text changes length.
            value_label = tk.Label(
                fields,
                textvariable=self.panel_values[field],
                font=PANEL_FONT,
                width=VALUE_WIDTH,
                height=EVENT_LINE_COUNT if field == "Last event" else 1,
                anchor="nw",
                justify="left",
            )
            value_label.configure(wraplength=value_label.winfo_reqwidth())
            value_label.grid(row=row, column=1, sticky="nw", padx=(12, 0), pady=2)

        self._build_legend(panel).pack(anchor="w", pady=(10, 0))
        return panel

    def _build_legend(self, parent: ttk.Frame) -> ttk.Frame:
        legend = ttk.Frame(parent)
        for row, (colour, text) in enumerate(LEGEND_ENTRIES):
            tk.Label(legend, background=colour, width=2, relief="solid", borderwidth=1).grid(
                row=row, column=0, pady=2
            )
            ttk.Label(legend, text=text, font=PANEL_FONT).grid(
                row=row, column=1, sticky="w", padx=(8, 0)
            )
        for row, (dash, text) in enumerate(
            (((), "Move"), ((5, 4), "Push by Trap 3")), start=len(LEGEND_ENTRIES)
        ):
            sample = tk.Canvas(legend, width=22, height=12, highlightthickness=0)
            sample.create_line(1, 6, 21, 6, fill=ROUTE_COLOUR, width=3, dash=dash)
            sample.grid(row=row, column=0)
            ttk.Label(legend, text=text, font=PANEL_FONT).grid(
                row=row, column=1, sticky="w", padx=(8, 0)
            )
        return legend

    def _build_controls(self, parent: ttk.Frame) -> ttk.Frame:
        controls = ttk.Frame(parent)
        ttk.Button(controls, text="Restart", command=self.restart).pack(side="left")
        ttk.Button(controls, text="Back", command=lambda: self.step(-1)).pack(side="left", padx=4)
        self.play_button = ttk.Button(controls, text="Play", command=self.toggle_playing)
        self.play_button.pack(side="left")
        ttk.Button(controls, text="Forward", command=lambda: self.step(1)).pack(side="left", padx=4)
        ttk.Button(controls, text="Show all", command=self.show_all).pack(side="left")
        ttk.Label(controls, text="Speed", font=PANEL_FONT).pack(side="left", padx=(20, 6))
        ttk.Scale(controls, from_=0.4, to=4.0, variable=self.speed, length=140).pack(side="left")
        return controls

    def _draw_map(self) -> None:
        self.cell_shapes = {}
        for cell, tile in self.world.tiles.items():
            centre_x, centre_y = self._get_canvas_centre(cell)
            self.cell_shapes[cell] = self.canvas.create_polygon(
                *(
                    coordinate
                    for corner in get_hex_corners((centre_x, centre_y), HEX_RADIUS - 2)
                    for coordinate in corner
                ),
                fill=get_tile_colour(tile),
                outline=BORDER_COLOUR,
            )
            label_text = get_cell_label(self.world, cell)
            if label_text:
                self._draw_text(
                    (centre_x, centre_y - HEX_RADIUS * 0.58),
                    label_text,
                    font=LABEL_FONT,
                    text_colour=TEXT_COLOUR,
                    backing_colour=get_tile_colour(tile),
                    tag="tile_label",
                )

    def _get_canvas_centre(self, cell: Cell) -> tuple[float, float]:
        centre_x, centre_y = get_cell_centre(cell, HEX_RADIUS)
        return (
            centre_x + HEX_RADIUS + MAP_MARGIN,
            centre_y + math.sqrt(3) / 2 * HEX_RADIUS + MAP_MARGIN,
        )

    def restart(self) -> None:
        self.pause()
        self.position = 0
        self.redraw()

    def show_all(self) -> None:
        self.pause()
        self.position = self.last_position
        self.redraw()

    def step(self, change: int) -> None:
        self.pause()
        self.position = min(max(self.position + change, 0), self.last_position)
        self.redraw()

    def toggle_playing(self) -> None:
        if self.is_playing:
            self.pause()
        else:
            self.play()

    def play(self) -> None:
        if self.position >= self.last_position:
            self.position = 0
        self.is_playing = True
        self.play_button.configure(text="Pause")
        self._advance_frame()

    def pause(self) -> None:
        if self.scheduled_frame is not None:
            self.root.after_cancel(self.scheduled_frame)
            self.scheduled_frame = None
        self.is_playing = False
        self.frame = 0
        self.play_button.configure(text="Play")

    def close(self) -> None:
        self.pause()
        self.root.destroy()

    def _advance_frame(self) -> None:
        self.scheduled_frame = None
        if self.is_search_view:
            states_per_frame = max(1, self.last_position // SEARCH_FRAME_COUNT)
            self.position = min(self.position + states_per_frame, self.last_position)
            self.redraw()
        else:
            self.frame += 1
            if self.frame >= FRAMES_PER_MOVE:
                self.frame = 0
                self.position += 1
                self.redraw()
            else:
                self._place_marker()

        if self.position >= self.last_position:
            self.pause()
            return
        delay_ms = max(1, round(FRAME_DELAY_MS / self.speed.get()))
        self.scheduled_frame = self.root.after(delay_ms, self._advance_frame)

    def redraw(self) -> None:
        self.canvas.delete("overlay")
        for cell, shape in self.cell_shapes.items():
            self.canvas.itemconfigure(
                shape, fill=get_tile_colour(self.world.tiles[cell]), outline=BORDER_COLOUR, width=1
            )
        if self.is_search_view:
            self._draw_explored_cells()
        else:
            self._draw_route()
            self._place_marker()
        self.canvas.tag_raise("tile_label")
        self._update_panel()

    def _draw_route(self) -> None:
        move_numbers: dict[Cell, list[str]] = {}
        for number, move in enumerate(self.result.moves[: self.position], start=1):
            move_numbers.setdefault(move.to_cell, []).append(str(number))
            points = [self._get_canvas_centre(cell) for cell in (move.from_cell, *move.path)]
            for index, (start, end) in enumerate(zip(points, points[1:])):
                self.canvas.create_line(
                    *start, *end, fill=ROUTE_COLOUR, width=3, dash=() if index == 0 else (5, 4),
                    tags="overlay",
                )
        for cell, numbers in move_numbers.items():
            self._draw_badge(cell, ",".join(numbers))

    def _draw_explored_cells(self) -> None:
        explored_cells = self.result.explored_cells[: self.position]
        for cell, visit_count in Counter(explored_cells).items():
            self.canvas.itemconfigure(self.cell_shapes[cell], outline=ROUTE_COLOUR, width=3)
            self._draw_badge(cell, f"x{visit_count}")
        if explored_cells:
            self.canvas.itemconfigure(
                self.cell_shapes[explored_cells[-1]], outline=CURRENT_CELL_COLOUR, width=4
            )

    def _draw_badge(self, cell: Cell, text: str) -> None:
        centre_x, centre_y = self._get_canvas_centre(cell)
        self._draw_text(
            (centre_x, centre_y + HEX_RADIUS * 0.52),
            text,
            font=NUMBER_FONT,
            text_colour=ROUTE_COLOUR,
            backing_colour="white",
            tag="overlay",
        )

    def _draw_text(
        self,
        centre: tuple[float, float],
        text: str,
        font: tuple[str, int, str],
        text_colour: str,
        backing_colour: str,
        tag: str,
    ) -> None:
        """Write text on a filled backing so that route lines do not cross it."""
        label = self.canvas.create_text(*centre, text=text, font=font, fill=text_colour, tags=tag)
        left, top, right, bottom = self.canvas.bbox(label)
        backing = self.canvas.create_rectangle(
            left - 2, top, right + 2, bottom, fill=backing_colour, outline="", tags=tag
        )
        self.canvas.tag_lower(backing, label)

    def _place_marker(self) -> None:
        self.canvas.delete("marker")
        centre_x, centre_y = self._get_marker_centre()
        self.canvas.create_oval(
            centre_x - 8, centre_y - 8, centre_x + 8, centre_y + 8,
            fill=ROUTE_COLOUR, outline="white", width=2, tags=("overlay", "marker"),
        )

    def _get_marker_centre(self) -> tuple[float, float]:
        moves = self.result.moves
        if self.position >= len(moves):
            return self._get_canvas_centre(moves[-1].to_cell if moves else self.world.start_cell)
        move = moves[self.position]
        points = [self._get_canvas_centre(cell) for cell in (move.from_cell, *move.path)]
        segment, fraction = divmod(self.frame / FRAMES_PER_MOVE * (len(points) - 1), 1)
        start, end = points[int(segment)], points[int(segment) + 1]
        return (
            start[0] + (end[0] - start[0]) * fraction,
            start[1] + (end[1] - start[1]) * fraction,
        )

    def _update_panel(self) -> None:
        if self.is_search_view:
            values = {
                "Progress": f"State {self.position} of {self.last_position}",
                "Last event": "Badges count how often a cell was explored.",
            }
        else:
            values = self._get_route_values()
        values["States explored"] = str(self.result.explored_count)
        for field, variable in self.panel_values.items():
            variable.set(values.get(field, "-"))

    def _get_route_values(self) -> dict[str, str]:
        completed_moves = self.result.moves[: self.position]
        last_move = completed_moves[-1] if completed_moves else None
        state = last_move.next_state if last_move else State(self.world.start_cell)
        return {
            "Progress": f"Move {self.position} of {self.last_position}",
            "Energy per step": format_number(get_energy_per_step(self.world, state)),
            "Steps per cell": format_number(get_steps_per_cell(self.world, state)),
            "Total energy": format_number(sum(move.energy for move in completed_moves)),
            "Total steps": format_number(sum(move.steps for move in completed_moves)),
            "Treasures": f"{len(state.collected)} of {len(self.world.treasure_cells)}",
            "Last event": "; ".join(last_move.events) if last_move and last_move.events else "-",
        }


def show_viewer(world: World, routes: Mapping[str, SearchResult]) -> None:
    """Open the window, start the first animation and wait until it is closed."""
    root = tk.Tk()
    viewer = RouteViewer(root, world, routes)
    root.after(START_DELAY_MS, viewer.play)
    root.mainloop()
