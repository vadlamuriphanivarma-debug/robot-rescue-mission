"""Mission-control telemetry, AI decision panel, legend and academic AI section."""
from __future__ import annotations

import solara

from game.game_controller import MODE_AI, GameSnapshot
from ui import theme as T


@solara.component
def Telemetry(snap: GameSnapshot, compact: bool = False):
    sc = T.STATE_COLORS.get(snap.state, T.TEXT)
    with solara.Div(style={
        "display": "flex", "flex-direction": "column", "gap": "7px",
        "background": "transparent", "width": "100%",
    }):
        if not compact:
            T.heading("MISSION CONTROL")

        with solara.Div(classes=["rr-stat-grid"], style={"background": "transparent"}):
            T.tile("Status", snap.state, sc, compact=True)
            T.tile("Time left", snap.time_text, "#ff6b6b" if snap.time_left <= 15 else T.ACCENT, compact=True)
            T.tile("Score", snap.score, "#ffd400", compact=True)
            T.tile("Rescued", f"{snap.rescued} / {snap.total_humans}", T.C_HUMAN_DONE, compact=True)

        # Objective highlight bar (always dark!)
        with solara.Div(style={
            "display": "flex", "align-items": "center", "justify-content": "space-between",
            "gap": "10px", "padding": "6px 10px", "border-radius": "7px",
            "background": "linear-gradient(90deg, #07192e 0%, #091426 100%)",
            "border": f"1px solid {T.PANEL_BORDER}",
            "border-left": f"3px solid {sc}",
        }):
            T.label("Current objective")
            solara.Div(children=[snap.objective], style={
                "font-size": "14px", "font-weight": "800", "color": T.ACCENT,
                "letter-spacing": "0.8px", "font-family": T.FONT,
                "text-shadow": f"0 0 10px {T.ACCENT}55", "text-align": "right",
            })

        with solara.Div(classes=["rr-stat-grid"], style={"background": "transparent"}):
            T.tile("Path len", snap.path_length if snap.path_length or snap.astar_status != "IDLE" else "-", compact=True)
            T.tile("Explored", snap.nodes_explored if snap.nodes_explored or snap.astar_status != "IDLE" else "-", compact=True)
            T.tile("Path cost", snap.path_cost if snap.path_cost or snap.astar_status != "IDLE" else "-", compact=True)
            T.tile("A* status", snap.astar_status, "#ffd400" if snap.astar_status == "SEARCHING" else T.TEXT, compact=True)

        with solara.Div(classes=["rr-stat-grid"], style={"background": "transparent"}):
            if snap.target_kind == "human":
                T.tile("Target", f"HUMAN #{snap.target_id}", T.C_HUMAN, compact=True)
                T.tile("Distance", f"{snap.distance} cells", compact=True)
                T.tile("Moves", snap.moves, compact=True)
            elif snap.target_kind == "safe":
                T.tile("Target", "SAFE ZONE", T.C_SAFE, compact=True)
                T.tile("Distance", f"{snap.distance} cells", compact=True)
                T.tile("Moves", snap.moves, compact=True)
            else:
                T.tile("Target", "-", compact=True)
                T.tile("Moves", snap.moves, compact=True)
                T.tile("Invalid", snap.invalid_moves, "#ff8a80" if snap.invalid_moves else T.TEXT, compact=True)
            T.tile("Remaining", f"{snap.path_remaining} cells", compact=True)

        msg_color = "#ff8a80" if any(k in snap.message.lower() for k in ("blocked", "no path", "failed", "invalid")) else "#b9d7ff"
        solara.Div(children=["▸ " + snap.message], style={
            "background": "#050c19", "border": f"1px solid {T.PANEL_BORDER}",
            "border-radius": "6px", "padding": "6px 9px", "font-family": T.MONO,
            "font-size": "12px", "color": msg_color, "min-height": "28px",
            "display": "flex", "align-items": "center",
        })


@solara.component
def AIDecisionPanel(snap: GameSnapshot, compact: bool = False):
    with solara.Div(style={
        "display": "flex", "flex-direction": "column", "gap": "5px",
        "background": "transparent", "width": "100%",
    }):
        if not compact:
            T.heading("AI DECISION PANEL")
        if snap.mode != MODE_AI and not snap.hint:
            solara.Div(
                children=["Switch to AI AUTONOMOUS (or turn on A* HINT in Manual mode) to see live A* search reasoning."],
                style={"color": T.MUTED, "font-size": "11px", "font-family": T.FONT},
            )
        if snap.candidates and snap.target_kind != "safe":
            T.label("Candidate humans (A* cost from robot)")
            path_costs = {vid: (cost if found else None) for vid, _route, cost, found in snap.human_paths}
            for vid, pos, man, cost in snap.candidates:
                chosen = vid == snap.target_id
                live_cost = path_costs.get(vid, cost)
                txt = (f"{'► ' if chosen else '  '}HUMAN #{vid} at {pos}  manhattan={man}  "
                       f"A* path={'unreachable' if live_cost is None else live_cost}")
                solara.Div(children=[txt], style={
                    "font-family": T.MONO, "font-size": "11px", "white-space": "pre-wrap",
                    "color": T.C_HUMAN if chosen else T.MUTED,
                    "font-weight": "700" if chosen else "400",
                })
        elif snap.human_paths and snap.target_kind != "safe":
            T.label("Live A* routes to every human")
            palette = {1: "#ffd400", 2: "#00e5ff", 3: "#ff66cc", 4: "#ff9f43", 5: "#a3ff00"}
            with solara.Div(style={"display": "flex", "flex-wrap": "wrap", "gap": "6px 12px", "background": "transparent"}):
                for vid, _route, cost, found in snap.human_paths:
                    col = palette.get(vid, T.C_PATH_RESCUE)
                    txt = f"H{vid}: {'path ' + str(cost) + ' cells' if found else 'unreachable'}"
                    solara.Div(children=[txt], style={"font-family": T.MONO, "font-size": "11px", "color": col, "font-weight": "700"})
        if snap.safe_path and snap.target_kind == "safe":
            T.label("A* return route to safe zone")
            solara.Div(children=[f"SAFE ZONE: {len(snap.safe_path) - 1} cells"],
                       style={"font-family": T.MONO, "font-size": "11px", "color": T.C_PATH_RETURN, "font-weight": "700"})
        if snap.last_expand:
            (cell, g, h, f) = snap.last_expand
            T.label("Last expanded node", **{"margin-top": "4px"})
            solara.Div(children=[f"{cell}   g={g}  h={h}  f=g+h={f}"],
                       style={"font-family": T.MONO, "font-size": "11px", "color": T.ACCENT})
        T.label("Mission log", **{"margin-top": "4px"})
        with solara.Div(style={
            "background": "#050c19", "border": f"1px solid {T.PANEL_BORDER}",
            "border-radius": "6px", "padding": "6px 9px",
            "max-height": "92px", "overflow-y": "auto",
            "display": "flex", "flex-direction": "column", "gap": "2px",
        }):
            if not snap.log:
                solara.Div(children=["-"], style={"color": T.MUTED, "font-size": "11px", "font-family": T.MONO})
            for i, line in enumerate(snap.log):
                solara.Div(children=[line], style={
                    "font-family": T.MONO, "font-size": "11px",
                    "color": T.TEXT if i == 0 else T.MUTED,
                }).key(f"log-{i}-{line}")


def _swatch(color: str, text: str, glyph: str = "", border: str = "none", fg: str = "#fff"):
    with solara.Div(style={
        "display": "flex", "align-items": "center", "gap": "6px",
        "min-width": "0", "background": "transparent",
    }):
        solara.Div(children=[glyph], style={
            "width": "18px", "height": "18px", "min-width": "18px",
            "border-radius": "4px", "background": color, "border": border,
            "display": "flex", "align-items": "center", "justify-content": "center",
            "font-size": "10px", "font-weight": "900", "color": fg,
            "box-shadow": f"0 0 5px {color}66",
        })
        solara.Div(children=[text], style={
            "font-size": "11px", "color": T.TEXT, "font-family": T.FONT,
            "white-space": "nowrap", "overflow": "hidden", "text-overflow": "ellipsis",
        })


@solara.component
def Legend(compact: bool = False):
    with solara.Div(style={"background": "transparent", "width": "100%"}):
        if not compact:
            T.heading("LEGEND", **{"margin-bottom": "6px"})
        with solara.Div(classes=["rr-legend-grid"], style={"background": "transparent"}):
            _swatch("linear-gradient(135deg,#00c8ff,#2563eb)", "Robot (R / R+n)", "R", "1px solid #dbeafe")
            _swatch("linear-gradient(135deg,#ff6b42,#e63e24)", "Human (H1–H5)", "H", "1px solid #ffaa90")
            _swatch("#0c4d2d", "Safe Zone", "✚", f"1px solid {T.C_SAFE}", fg="#6effad")
            _swatch("#526074", "Obstacle / Wall", "▦", "1px solid #3c485a", fg="#1f2733")
            _swatch("#ffd400", "Path · Human #1", "→", "1px solid #ffd400", fg="#111827")
            _swatch("#00e5ff", "Path · Human #2", "→", "1px solid #00e5ff", fg="#111827")
            _swatch("#ff66cc", "Path · Human #3", "→", "1px solid #ff66cc", fg="#111827")
            _swatch(T.C_PATH_RETURN, "Path · Safe Zone", "→", f"1px solid {T.C_PATH_RETURN}", fg="#111827")
            _swatch(T.C_CLOSED, "Explored (CLOSED)", "", "1px solid #8fd3ff")
            _swatch(T.C_OPEN, "Frontier (OPEN)", "", f"1px solid {T.ACCENT}")
            _swatch(T.C_EMPTY, "Unvisited Cell", "", f"1px solid {T.C_EMPTY_BORDER}")
            _swatch("#3c4758", "Rubble / Barrier", "▒", "1px solid #2a3342")


CONCEPTS_MD = """
**1. Intelligent Agent** - an entity that perceives its environment through sensors and acts on it through actuators to achieve goals. The rescue robot is a Mesa `RobotAgent`.

**2. Goal-based Agent** - chooses actions by asking *"will this bring me closer to my goal?"* Goals here: reach the nearest human, then reach the safe zone.

**3. A\\* Search** - best-first search that always expands the node with the lowest `f(n) = g(n) + h(n)`. It is complete and optimal when `h` is admissible.

**4. Heuristic** - an estimate of the remaining cost. We use the Manhattan distance `h = |x1-x2| + |y1-y2|`, which never over-estimates on a 4-connected grid.

**5. State Space** - the set of all situations the agent can be in: robot cell, each human's status, what is carried. Moves are the transitions.

**6. Path Planning** - computing a complete route *before* moving (robot -> human, then human -> safe zone) and then following it cell by cell.

**7. Obstacle Avoidance** - blocked cells are never generated as neighbours in A*, so routes automatically bend around walls, buildings and rubble.

**8. Autonomous Decision Making** - the AI mode runs the whole rescue loop alone: pick nearest human by A* cost -> plan -> move -> pick up -> re-plan -> deliver -> repeat.

**9. Agent-Based Modeling** - the world is a Mesa model whose agents (robot, victims, obstacles, safe-zone cells) live on a grid and change state step by step.

**10. Environment Perception** - `RobotAgent.sense()` returns its position, waiting humans, obstacles, safe cells and grid size; planning only uses this information.

---

### PEAS description

| | |
|---|---|
| **Performance** | Rescue all humans, minimise time, minimise path cost, avoid obstacles |
| **Environment** | Grid rescue environment, obstacles, humans, safe zone |
| **Actuators** | Robot movement (4 directions), human pickup, human delivery |
| **Sensors** | Robot position, human positions, obstacles, grid state, goal state |

**Environment properties:** fully observable, single-agent, deterministic, sequential, static (apart from the timer), discrete.
"""


@solara.component
def AIConcepts():
    """Collapsible academic section (always dark)."""
    show, set_show = solara.use_state(False)
    with solara.Div(style={"background": "transparent", "width": "100%"}):
        with solara.Div(style={
            "display": "flex", "align-items": "center", "gap": "12px",
            "flex-wrap": "wrap", "background": "transparent",
        }):
            solara.Button(
                ("▼ HIDE " if show else "▶ SHOW ") + "AI CONCEPTS / ABOUT AI / PEAS",
                on_click=lambda: set_show(not show),
                color="primary", outlined=not show,
                style={"font-weight": "700", "letter-spacing": "1px", "font-size": "11px", "height": "30px"},
            )
            solara.Div(
                children=["Viva notes: intelligent agent, goal-based agent, A*, heuristic, state space, PEAS"],
                style={"color": T.MUTED, "font-size": "11px", "font-family": T.FONT},
            )
        if show:
            with solara.Div(style={
                "background": T.PANEL, "color": T.TEXT, "padding": "10px 14px",
                "margin-top": "10px", "border-radius": "8px", "border": f"1px solid {T.PANEL_BORDER}",
            }):
                solara.Markdown(CONCEPTS_MD, style={"color": T.TEXT, "background": "transparent"})
