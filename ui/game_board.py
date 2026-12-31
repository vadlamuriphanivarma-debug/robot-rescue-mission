"""The rescue grid, drawn with Solara Div components (one component per cell)."""
from __future__ import annotations

from typing import Callable

import solara

from game.game_controller import GameSnapshot
from ui import theme as T

ARROWS = {(1, 0): "→", (-1, 0): "←", (0, 1): "↑", (0, -1): "↓"}


def cell_size(width: int) -> int:
    # Both 15x15 and 20x20 occupy ~558x558px so the whole grid fits cleanly on laptop screens.
    return 34 if width <= 15 else 25


def _cell_visual(snap: GameSnapshot, cell, path_dirs: dict, human_by_pos: dict, size: int, multi_paths: dict):
    """Return (text, style, classes) for one grid cell. Priority: robot > human > safe > obstacle > path > search."""
    base = {
        "width": f"{size}px", "height": f"{size}px", "box-sizing": "border-box",
        "display": "flex", "align-items": "center", "justify-content": "center",
        "font-size": f"{max(10, int(size * 0.48))}px", "font-weight": "800",
        "border": f"1px solid {T.C_EMPTY_BORDER}", "border-radius": "4px",
        "background": T.C_EMPTY, "color": T.TEXT, "font-family": T.FONT,
        "line-height": "1", "user-select": "none",
        "transition": "background-color 0.09s ease, border-color 0.09s ease",
    }
    classes: list[str] = []
    text = ""
    humans_here = human_by_pos.get(cell, [])
    waiting = [h for h in humans_here if h[2] == "WAITING"]
    delivered = [h for h in humans_here if h[2] == "DELIVERED"]
    is_safe = cell in snap.safe_cells

    if is_safe:
        base.update(
            background="#0c4d2d",
            border=f"1px solid {T.C_SAFE}",
            color="#6effad",
        )
        text = "✚" if not delivered else "✔"

    if cell in snap.obstacles:
        kind = snap.obstacles[cell]
        styles = {
            "wall": ("#3c4758", "1px solid #2a3342", "#1f2733", "█"),
            "building": ("#526074", "1px solid #3c485a", "#252e3c", "▦"),
            "rubble": ("#6d7684", "1px solid #4c5563", "#2b323d", "▒"),
        }
        col, brd, fg, glyph = styles.get(kind, styles["wall"])
        base.update(background=col, border=brd, color=fg)
        base["font-size"] = f"{max(9, int(size * 0.44))}px"
        text = glyph
    elif cell in multi_paths and cell != snap.robot_pos:
        entries = multi_paths[cell]
        preferred = next((e for e in entries if e[0] == snap.target_id), entries[0])
        _vid, direction, col, is_target = preferred
        if is_safe:
            base.update(color=col, border=f"2px solid {col}")
        else:
            base.update(
                background=col if is_target or snap.target_id == 0 else f"{col}d8",
                color="#0c1522",
                border=f"2px solid {col}" if is_target else f"1px solid {col}",
                **{"box-shadow": f"0 0 {11 if is_target else 5}px {col}99"},
            )
        text = direction
    elif cell in path_dirs and cell != snap.robot_pos:
        col = T.C_PATH_RETURN if snap.path_kind == "return" else T.C_PATH_RESCUE
        if is_safe:
            base.update(color=col, border=f"2px solid {col}")
        else:
            base.update(
                background=col,
                color="#141e00" if snap.path_kind == "return" else "#2a2200",
                border=f"1px solid {col}",
                **{"box-shadow": f"0 0 8px {col}aa"},
            )
        text = path_dirs[cell]
    elif cell in snap.closed:
        base.update(background=T.C_CLOSED, border="1px solid #8fd3ff", color="#0a2a40")
    elif cell in snap.open:
        base.update(background=T.C_OPEN, border=f"1px solid {T.ACCENT}")

    if waiting and cell != snap.robot_pos:
        h = waiting[0]
        is_target = snap.target_kind == "human" and snap.target_id == h[0]
        base.update(
            background="linear-gradient(135deg, #ff6b42 0%, #e63e24 100%)",
            color="#fff",
            border=f"2px solid {'#ffffff' if is_target else '#ffaa90'}",
            **{"box-shadow": f"0 0 {14 if is_target else 8}px {T.C_HUMAN}"},
        )
        base["font-size"] = f"{max(10, int(size * 0.43))}px"
        text = f"H{h[0]}"
    if cell == snap.target_pos and snap.target_kind == "safe" and cell != snap.robot_pos:
        base.update(**{"box-shadow": f"0 0 12px {T.C_SAFE}", "border": "2px solid #fff"})
    if cell == snap.robot_pos:
        carrying = snap.carrying_id > 0
        base.update(
            background="linear-gradient(135deg, #00c8ff 0%, #2563eb 100%)",
            color="#fff",
            border="2px solid #9ec5ff",
            **{"box-shadow": f"0 0 16px {T.C_ROBOT}, 0 0 4px #fff inset"},
        )
        text = f"R+{snap.carrying_id}" if carrying else "R"
        base["font-size"] = f"{max(10, int(size * (0.37 if carrying else 0.52)))}px"
        classes.append("rr-robot-cell")
    return text, base, classes


@solara.component
def GameBoardView(snap: GameSnapshot, on_next: Callable, on_retry: Callable,
                  on_resume: Callable, on_first: Callable):
    """Grid + overlays (paused / level complete / campaign won / failed)."""
    size = cell_size(snap.width)
    path_dirs = {}
    cells = list(snap.path)
    for i, cell in enumerate(cells):
        if i + 1 < len(cells):
            nxt = cells[i + 1]
            path_dirs[cell] = ARROWS.get((nxt[0] - cell[0], nxt[1] - cell[1]), "•")
        else:
            path_dirs[cell] = "◎"

    # Dedicated live A* overlays for all waiting humans: H1 yellow, H2 cyan, H3 magenta, H4 orange, H5 lime.
    path_palette = {1: "#ffd400", 2: "#00e5ff", 3: "#ff66cc", 4: "#ff9f43", 5: "#a3ff00"}
    multi_paths: dict = {}
    for vid, route, _cost, found in snap.human_paths:
        if not found or not route:
            continue
        col = path_palette.get(vid, T.C_PATH_RESCUE)
        for i, cell in enumerate(route):
            if cell == snap.robot_pos:
                continue
            if i + 1 < len(route):
                nxt = route[i + 1]
                direction = ARROWS.get((nxt[0] - cell[0], nxt[1] - cell[1]), "•")
            else:
                direction = "◎"
            multi_paths.setdefault(cell, []).append((vid, direction, col, vid == snap.target_id))

    if snap.safe_path and snap.robot_pos not in snap.safe_path[1:]:
        return_dirs = {}
        for i, cell in enumerate(snap.safe_path):
            if i + 1 < len(snap.safe_path):
                nxt = snap.safe_path[i + 1]
                return_dirs[cell] = ARROWS.get((nxt[0] - cell[0], nxt[1] - cell[1]), "•")
        for cell, direction in return_dirs.items():
            if cell != snap.robot_pos:
                multi_paths.setdefault(cell, []).insert(0, (0, direction, T.C_PATH_RETURN, snap.target_kind == "safe"))

    human_by_pos: dict = {}
    for h in snap.humans:
        human_by_pos.setdefault(h[1], []).append(h)

    grid_style = {
        "display": "grid",
        "grid-template-columns": f"repeat({snap.width}, {size}px)",
        "grid-template-rows": f"repeat({snap.height}, {size}px)",
        "gap": "2px", "padding": "9px", "background": "#030711",
        "border": f"2px solid {T.ACCENT2}", "border-radius": "10px",
        "box-shadow": f"0 0 20px {T.ACCENT2}55", "width": "fit-content",
        "box-sizing": "border-box",
    }
    with solara.Div(style={"position": "relative", "width": "fit-content", "margin": "0 auto"}) as root:
        with solara.Div(style=grid_style).key(f"board-{snap.level_number}-{snap.width}"):
            for y in range(snap.height - 1, -1, -1):
                for x in range(snap.width):
                    text, st, cls = _cell_visual(snap, (x, y), path_dirs, human_by_pos, size, multi_paths)
                    solara.Div(children=[text], style=st, classes=cls).key(f"cell-{x}-{y}")
        if snap.state == "PAUSED":
            _overlay("⏸ PAUSED", "Mission clock and AI are frozen.", T.STATE_COLORS["PAUSED"],
                     [("RESUME", on_resume)], snap)
        elif snap.state == "FAILED":
            _overlay("✖ MISSION FAILED", f"Time is up - rescued {snap.rescued} / {snap.total_humans}",
                     T.STATE_COLORS["FAILED"], [("RETRY LEVEL", on_retry)], snap)
        elif snap.state == "COMPLETED":
            if snap.level_number < 9:
                _overlay("✔ LEVEL COMPLETE", f"All {snap.total_humans} humans delivered", T.STATE_COLORS["COMPLETED"],
                         [("NEXT LEVEL ▶", on_next), ("REPLAY", on_retry)], snap, breakdown=True)
            else:
                _overlay("🏆 CAMPAIGN WON", "All 9 levels cleared - outstanding rescue work!",
                         T.STATE_COLORS["COMPLETED"],
                         [("REPLAY LEVEL 9", on_retry), ("BACK TO LEVEL 1", on_first)], snap, breakdown=True)
    return root


def _overlay(title: str, subtitle: str, color: str, buttons, snap: GameSnapshot, breakdown: bool = False):
    with solara.Div(style={
        "position": "absolute", "top": "0", "left": "0", "right": "0", "bottom": "0",
        "background": "rgba(3,7,16,0.84)", "backdrop-filter": "blur(4px)",
        "display": "flex", "flex-direction": "column",
        "align-items": "center", "justify-content": "center", "border-radius": "10px",
        "z-index": "5", "gap": "10px", "text-align": "center", "padding": "16px",
    }):
        solara.Div(children=[title], style={
            "font-size": "28px", "font-weight": "900", "color": color, "letter-spacing": "2.5px",
            "text-shadow": f"0 0 18px {color}", "font-family": T.FONT,
        })
        solara.Div(children=[subtitle], style={"color": T.TEXT, "font-size": "14px", "font-family": T.FONT})
        if breakdown:
            solara.Div(children=[f"FINAL SCORE  {snap.score}"], style={
                "font-size": "24px", "font-weight": "800", "color": T.ACCENT, "font-family": T.MONO,
            })
            for name, pts in snap.breakdown:
                solara.Div(children=[f"{name}: {pts:+d}"], style={
                    "color": T.MUTED, "font-size": "12px", "font-family": T.MONO,
                })
            solara.Div(children=[f"Time left {snap.time_text}   Moves {snap.moves}"], style={
                "color": T.MUTED, "font-size": "12px", "font-family": T.MONO,
            })
        with solara.Div(style={
            "display": "flex", "flex-wrap": "wrap", "gap": "10px",
            "margin-top": "8px", "justify-content": "center", "background": "transparent",
        }):
            for text, cb in buttons:
                solara.Button(text, on_click=cb, color="primary",
                              style={"font-weight": "700", "letter-spacing": "1.2px"})
