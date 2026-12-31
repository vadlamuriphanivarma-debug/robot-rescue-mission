"""Interactive controls - every button is a real Solara Button wired to the GameController."""
from __future__ import annotations

from typing import Callable

import solara

from game.game_controller import (MODE_AI, MODE_MANUAL, SPEEDS, GameSnapshot)
from game.levels import DIFFICULTIES
from ui import theme as T

BTN = {
    "font-weight": "700", "letter-spacing": "0.9px",
    "min-width": "0", "font-size": "11px", "height": "32px",
    "padding": "0 11px",
}
BTN_SM = {
    "font-weight": "700", "letter-spacing": "0.7px",
    "min-width": "0", "font-size": "10px", "height": "28px",
    "padding": "0 9px",
}


def _choice_button(text: str, active: bool, on_click, style=None) -> None:
    """A selector button: filled when selected, outlined otherwise."""
    solara.Button(text, on_click=on_click, color="primary" if active else None,
                  outlined=not active, style=style or BTN_SM)


@solara.component
def ModeSelector(snap: GameSnapshot, on_mode: Callable[[str], None]):
    with solara.Div(style={"background": "transparent", "display": "flex", "flex-direction": "column", "gap": "4px"}):
        T.label("Mode")
        with solara.Div(style={"display": "flex", "gap": "6px", "flex-wrap": "wrap", "background": "transparent"}):
            for mode in (MODE_MANUAL, MODE_AI):
                _choice_button(mode, snap.mode == mode, lambda m=mode: on_mode(m), style=BTN_SM)


@solara.component
def LevelSelector(snap: GameSnapshot, on_level: Callable[[int], None]):
    """Difficulty row + level buttons (EASY / MEDIUM / HARD -> Level 1..9)."""
    def pick_difficulty(name: str) -> None:
        if name != snap.difficulty:
            on_level(DIFFICULTIES[name][0])

    with solara.Div(style={"background": "transparent", "display": "flex", "flex-direction": "column", "gap": "6px"}):
        with solara.Div(style={"display": "flex", "align-items": "center", "gap": "8px", "flex-wrap": "wrap", "background": "transparent"}):
            T.label("Difficulty", **{"min-width": "64px"})
            with solara.Div(style={"display": "flex", "gap": "5px", "flex-wrap": "wrap", "background": "transparent"}):
                for name in DIFFICULTIES:
                    _choice_button(name, snap.difficulty == name, lambda n=name: pick_difficulty(n))
        with solara.Div(style={"display": "flex", "align-items": "center", "gap": "8px", "flex-wrap": "wrap", "background": "transparent"}):
            T.label("Level", **{"min-width": "64px"})
            with solara.Div(style={"display": "flex", "gap": "5px", "flex-wrap": "wrap", "background": "transparent"}):
                for n in DIFFICULTIES[snap.difficulty]:
                    current = n == snap.level_number
                    solara.Button(f"Level {n}", on_click=lambda n=n: on_level(n),
                                  color="primary" if current else None, outlined=not current,
                                  style=BTN_SM).key(f"lvl-{n}")
        solara.Div(children=[f"{snap.level_name}: {snap.level_description}"],
                   style={"color": T.MUTED, "font-size": "11px", "font-family": T.FONT, "margin-top": "2px"})


@solara.component
def MissionButtons(snap: GameSnapshot, on_start: Callable, on_pause: Callable,
                   on_resume: Callable, on_reset: Callable):
    can_start = snap.state in ("READY", "RESET")
    can_pause = snap.state in ("RUNNING", "RESCUING", "RETURNING")
    can_resume = snap.state == "PAUSED"
    with solara.Div(style={
        "display": "grid", "grid-template-columns": "1.25fr 0.9fr 0.95fr 0.85fr",
        "gap": "6px", "width": "100%", "background": "transparent",
    }):
        solara.Button("START MISSION", on_click=on_start, disabled=not can_start,
                      color="success", style={**BTN, "width": "100%"})
        solara.Button("PAUSE", on_click=on_pause, disabled=not can_pause,
                      color="warning", style={**BTN, "width": "100%"})
        solara.Button("RESUME", on_click=on_resume, disabled=not can_resume,
                      color="primary", style={**BTN, "width": "100%"})
        solara.Button("RESET", on_click=on_reset,
                      color="error", style={**BTN, "width": "100%"})


@solara.component
def SpeedSelector(snap: GameSnapshot, on_speed: Callable[[str], None]):
    with solara.Div(style={"background": "transparent", "display": "flex", "flex-direction": "column", "gap": "4px"}):
        T.label("AI speed")
        with solara.Div(style={"display": "flex", "gap": "5px", "flex-wrap": "wrap", "background": "transparent"}):
            for name in SPEEDS:
                _choice_button(name, snap.speed == name, lambda n=name: on_speed(n), style=BTN_SM)


@solara.component
def CompactControlPad(snap: GameSnapshot, on_move: Callable[[int, int], None],
                      on_hint: Callable[[bool], None]):
    """Compact inline D-pad + A* hint toggle for the CONTROLS panel."""
    enabled = (snap.mode == MODE_MANUAL and snap.state not in ("COMPLETED", "FAILED", "PAUSED"))
    pad = {
        "width": "34px", "height": "30px", "font-size": "15px",
        "font-weight": "800", "min-width": "0", "padding": "0",
    }

    def arrow_btn(arrow: str, dx: int, dy: int):
        solara.Button(arrow, on_click=lambda: on_move(dx, dy),
                      disabled=not enabled, color="primary", style=pad)

    with solara.Div(style={
        "display": "flex", "align-items": "center", "justify-content": "space-between",
        "gap": "8px", "flex-wrap": "wrap", "background": "#060e1c",
        "border": f"1px solid {T.PANEL_BORDER}", "border-radius": "7px",
        "padding": "5px 9px",
    }):
        with solara.Div(style={"display": "flex", "align-items": "center", "gap": "4px", "background": "transparent"}):
            T.label("D-PAD", **{"margin-right": "4px"})
            arrow_btn("←", -1, 0)
            arrow_btn("↑", 0, 1)
            arrow_btn("↓", 0, -1)
            arrow_btn("→", 1, 0)
        solara.Button(
            "A* HINT: ON" if snap.hint else "A* HINT: OFF",
            on_click=lambda: on_hint(not snap.hint),
            disabled=snap.mode != MODE_MANUAL,
            color="primary" if snap.hint else None,
            outlined=not snap.hint,
            style=BTN_SM,
        )


@solara.component
def ControlPad(snap: GameSnapshot, on_move: Callable[[int, int], None],
               on_hint: Callable[[bool], None]):
    """Manual pilot D-pad: [↑] / [←][●][→] / [↓] (mouse / touch)."""
    enabled = (snap.mode == MODE_MANUAL and snap.state not in ("COMPLETED", "FAILED", "PAUSED"))
    pad = {"width": "64px", "height": "64px", "font-size": "28px", "font-weight": "800", "min-width": "0"}

    def key(arrow: str, dx: int, dy: int):
        solara.Button(arrow, on_click=lambda: on_move(dx, dy), disabled=not enabled,
                      color="primary", style=pad)

    with solara.Div(style={
        "display": "flex", "flex-direction": "column", "align-items": "center",
        "gap": "6px", "background": "transparent",
    }):
        key("↑", 0, 1)
        with solara.Div(style={"display": "flex", "gap": "6px", "align-items": "center", "background": "transparent"}):
            key("←", -1, 0)
            solara.Div(children=["ROBOT"], style={
                "width": "64px", "height": "64px", "display": "flex", "align-items": "center",
                "justify-content": "center", "border-radius": "50%", "font-size": "10px",
                "font-weight": "800", "color": T.ACCENT, "border": f"2px solid {T.ACCENT}",
                "box-shadow": f"0 0 12px {T.ACCENT}88", "font-family": T.FONT,
            })
            key("→", 1, 0)
        key("↓", 0, -1)
        solara.Div(children=["Pad active in MANUAL PILOT mode" if enabled else
                             ("Switch to MANUAL PILOT to use the pad" if snap.mode != MODE_MANUAL
                              else "Pad locked (paused / mission over)")],
                   style={"font-size": "11px", "color": T.MUTED, "font-family": T.FONT})
        solara.Button("A* HINT: ON" if snap.hint else "A* HINT: OFF", on_click=lambda: on_hint(not snap.hint),
                      disabled=snap.mode != MODE_MANUAL, color="primary" if snap.hint else None,
                      outlined=not snap.hint, style=BTN_SM)
