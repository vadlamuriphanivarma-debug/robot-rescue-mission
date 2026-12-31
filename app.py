"""ROBOT RESCUE MISSION - Solara application entry point.

Run with:   python -m solara run app.py
"""
from __future__ import annotations

import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from typing import Callable

import solara  # noqa: E402
import solara.lab  # noqa: E402

from game.game_controller import MODE_AI, GameController  # noqa: E402
from ui import theme as T  # noqa: E402
from ui.controls import (  # noqa: E402
    CompactControlPad,
    LevelSelector,
    MissionButtons,
    ModeSelector,
    SpeedSelector,
)
from ui.dashboard import AIConcepts, AIDecisionPanel, Legend, Telemetry  # noqa: E402
from ui.game_board import GameBoardView  # noqa: E402

solara.lab.theme.dark = True
TICK_SECONDS = 0.08          # simulation tick interval (exact elapsed dt keeps timer/AI accurate)
MIN_UI_GAP = 0.12            # minimum quiet pause AFTER a render finishes (~8 FPS max background refresh)
ADAPTIVE_GAP_FACTOR = 2.0    # wait >= 2x last render duration on slower PCs / larger 20x20 grids
MAX_UI_GAP = 0.60            # upper bound so UI stays responsive even on very slow machines
RENDER_TIMEOUT = 1.50        # safety valve so the ticker can never stall permanently


class _RenderGate:
    """Thread-safe backpressure gate for Reacton/Solara background updates.

    Prevents the background ticker thread from mutating reactive state while a
    render pass is in flight (which triggers Reacton's RuntimeError:
    'Too many renders triggered, your render loop does not stop' on dense
    20x20 grids in Levels 5-9).
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._rendering = False
        self._push_started_at = 0.0
        self._last_render_end = 0.0
        self._last_render_dur = 0.0

    def begin_push(self) -> None:
        """Mark a foreground (click/keyboard) render as in flight."""
        now = time.monotonic()
        with self._lock:
            self._rendering = True
            self._push_started_at = now

    def try_begin_push(self) -> bool:
        """Atomically reserve a render slot for the background ticker, if idle."""
        now = time.monotonic()
        with self._lock:
            if self._rendering:
                if now - self._push_started_at < RENDER_TIMEOUT:
                    return False
                # Safety release if a previous effect was coalesced or skipped.
                self._rendering = False
                self._last_render_end = now
            gap = max(MIN_UI_GAP, min(MAX_UI_GAP, self._last_render_dur * ADAPTIVE_GAP_FACTOR))
            if (now - self._last_render_end) < gap:
                return False
            self._rendering = True
            self._push_started_at = now
            return True

    def end_render(self) -> None:
        """Called from solara.use_effect after every committed render pass."""
        now = time.monotonic()
        with self._lock:
            if self._rendering:
                self._last_render_dur = max(0.0, now - self._push_started_at)
            self._rendering = False
            self._last_render_end = now


@solara.component_vue("ui/KeyboardPilot.vue")
def KeyboardPilot(event_key_down: Callable):
    pass


@solara.component
def Header(mode: str, state: str):
    """Sleek compact header bar so the full rescue grid fits above the fold."""
    mode_col = T.ACCENT if mode == MODE_AI else "#38bdf8"
    sc = T.STATE_COLORS.get(state, T.TEXT)
    with solara.Div(style={
        "display": "flex", "align-items": "center", "justify-content": "space-between",
        "gap": "12px", "padding": "8px 14px", "flex-wrap": "wrap",
        "background": "linear-gradient(90deg, #071327 0%, #0b1933 50%, #071327 100%)",
        "border": f"1px solid {T.PANEL_BORDER}", "border-radius": "10px",
        "box-shadow": f"0 0 18px {T.ACCENT2}2e", "font-family": T.FONT,
    }):
        with solara.Div(style={"display": "flex", "align-items": "center", "gap": "10px", "background": "transparent"}):
            solara.Div(children=["🤖"], style={"font-size": "24px", "line-height": "1"})
            with solara.Div(style={"background": "transparent"}):
                solara.Div(children=["ROBOT RESCUE MISSION"], style={
                    "font-size": "20px", "font-weight": "900", "letter-spacing": "3px",
                    "color": T.ACCENT, "text-shadow": f"0 0 14px {T.ACCENT}77",
                    "font-family": T.FONT, "line-height": "1.1",
                })
                solara.Div(children=["Autonomous Emergency Response  ·  Mesa Agents  ·  A* Path Planning  ·  Solara UI"], style={
                    "font-size": "10px", "letter-spacing": "1.6px", "color": T.MUTED,
                    "font-family": T.FONT, "margin-top": "2px",
                })
        with solara.Div(style={"display": "flex", "gap": "8px", "align-items": "center", "flex-wrap": "wrap", "background": "transparent"}):
            solara.Div(children=[mode], style={
                "padding": "5px 10px", "border": f"1px solid {mode_col}", "border-radius": "6px",
                "color": mode_col, "background": "#07162b", "font-size": "10px",
                "font-weight": "800", "letter-spacing": "1px", "white-space": "nowrap",
            })
            solara.Div(children=[state], style={
                "padding": "5px 10px", "border": f"1px solid {sc}", "border-radius": "6px",
                "color": sc, "background": "#091221", "font-size": "10px",
                "font-weight": "800", "letter-spacing": "1px", "white-space": "nowrap",
            })
            solara.Div(children=["● SYSTEM ONLINE"], style={
                "padding": "5px 10px", "border": f"1px solid {T.C_SAFE}", "border-radius": "6px",
                "color": "#22e07a", "background": "#061a17", "font-size": "10px",
                "font-weight": "800", "letter-spacing": "1px", "white-space": "nowrap",
            })


@solara.component
def Page():
    solara.Title("Robot Rescue Mission")
    solara.Style(T.GLOBAL_CSS)

    controller = solara.use_memo(GameController, [])
    initial = solara.use_memo(controller.snapshot, [])
    state = solara.use_reactive(initial)
    gate = solara.use_memo(_RenderGate, [])

    # Runs after every committed render pass; releases the ticker with adaptive cooldown.
    solara.use_effect(gate.end_render)

    def refresh() -> None:
        gate.begin_push()
        try:
            state.set(controller.snapshot())
        except Exception:
            gate.end_render()
            raise

    def act(fn, *args):
        def run(*_ignored):
            fn(*args)
            refresh()
        return run

    def ticker(cancel):
        last = time.monotonic()
        dirty = False
        while not cancel.is_set():
            time.sleep(TICK_SECONDS)
            if cancel.is_set():
                break
            now = time.monotonic()
            dt, last = now - last, now
            try:
                if controller.tick(dt):
                    dirty = True
            except Exception as exc:
                controller.message = f"Internal error: {exc}"
                dirty = True
            if dirty and not cancel.is_set() and gate.try_begin_push():
                try:
                    snap_next = controller.snapshot()
                    dirty = False
                    state.set(snap_next)
                except Exception:
                    # Do NOT trigger another render inside an error handler.
                    dirty = True
                    gate.end_render()

    solara.use_thread(ticker, dependencies=[], intrusive_cancel=False)
    snap = state.value

    on_mode = lambda m: act(controller.set_mode, m)()  # noqa: E731
    on_level = lambda n: act(controller.select_level, n)()  # noqa: E731
    on_speed = lambda s: act(controller.set_speed, s)()  # noqa: E731
    on_hint = lambda v: act(controller.set_hint, v)()  # noqa: E731
    on_move = lambda dx, dy: act(controller.manual_move, dx, dy)()  # noqa: E731
    on_start = act(controller.start_game)
    on_pause = act(controller.pause_game)
    on_resume = act(controller.resume_game)
    on_reset = act(controller.reset_game)
    on_next = act(controller.next_level)
    on_first = lambda: act(controller.select_level, 1)()  # noqa: E731

    def handle_keyboard_event(event):
        if not isinstance(event, dict):
            return
        key = str(event.get("key", ""))
        code = str(event.get("code", ""))
        snap_now = controller.snapshot()
        key_moves = {
            "ArrowUp": (0, 1), "Up": (0, 1), "w": (0, 1), "W": (0, 1),
            "ArrowDown": (0, -1), "Down": (0, -1), "s": (0, -1), "S": (0, -1),
            "ArrowLeft": (-1, 0), "Left": (-1, 0), "a": (-1, 0), "A": (-1, 0),
            "ArrowRight": (1, 0), "Right": (1, 0), "d": (1, 0), "D": (1, 0),
        }
        code_moves = {
            "ArrowUp": (0, 1), "KeyW": (0, 1),
            "ArrowDown": (0, -1), "KeyS": (0, -1),
            "ArrowLeft": (-1, 0), "KeyA": (-1, 0),
            "ArrowRight": (1, 0), "KeyD": (1, 0),
        }
        move = key_moves.get(key) or code_moves.get(code)
        if move is not None:
            if snap_now.mode != "MANUAL PILOT":
                controller.message = "AI mode is active — switch to MANUAL PILOT to drive with arrow keys"
                refresh()
                return
            if snap_now.state in ("COMPLETED", "FAILED"):
                return
            dx, dy = move
            controller.manual_move(dx, dy)
            refresh()
        elif key in (" ", "Spacebar", "Space") or code == "Space":
            if snap_now.state in ("RUNNING", "RESCUING", "RETURNING"):
                controller.pause_game()
                refresh()
            elif snap_now.state == "PAUSED":
                controller.resume_game()
                refresh()
        elif key in ("r", "R") or code == "KeyR":
            controller.reset_game()
            refresh()

    with solara.Div(classes=["rr-root"]):
        with solara.Div(classes=["rr-shell"]):
            Header(snap.mode, snap.state)
            solara.Div(style={"height": "10px"})

            # MAIN 2-COLUMN WORKSPACE: Grid fits tightly on the left with zero empty gap;
            # CONTROLS, MISSION CONTROL, and LEGEND sit snugly beside it on the right.
            with solara.Div(classes=["rr-main-grid"]):
                # LEFT — tightly fitted RESCUE GRID card (no empty side space!)
                with solara.Div(
                    classes=["rr-grid-card"],
                    style={
                        **T.panel_style(padding="10px 12px"),
                        "width": "fit-content",
                        "display": "flex",
                        "flex-direction": "column",
                        "justify-content": "space-between",
                        "gap": "8px",
                    },
                ):
                    with solara.Div(style={"background": "transparent"}):
                        T.section_header(
                            "▦",
                            "RESCUE GRID",
                            right_badge=f"LVL {snap.level_number} · {snap.difficulty} · {snap.level_name.upper()}",
                        )
                        GameBoardView(
                            snap,
                            on_next=on_next,
                            on_retry=on_reset,
                            on_resume=on_resume,
                            on_first=on_first,
                        )
                    # Compact live footer bar aligned cleanly with the right panel's bottom edge
                    carrying_txt = f"HUMAN #{snap.carrying_id}" if snap.carrying_id else "NONE"
                    waiting_count = sum(1 for h in snap.humans if h[2] == "WAITING")
                    with solara.Div(style={
                        "display": "flex", "align-items": "center", "justify-content": "space-between",
                        "gap": "10px", "flex-wrap": "wrap", "padding": "6px 10px",
                        "border-radius": "7px", "background": "#060e1c",
                        "border": f"1px solid {T.PANEL_BORDER}", "font-family": T.MONO,
                        "font-size": "11px", "color": T.MUTED,
                    }):
                        solara.Div(children=[f"POS: {snap.robot_pos}"], style={"color": T.ACCENT, "font-weight": "700"})
                        solara.Div(children=[f"CARRYING: {carrying_txt}"], style={"color": T.C_HUMAN if snap.carrying_id else T.TEXT, "font-weight": "700"})
                        solara.Div(children=[f"WAITING: {waiting_count}"], style={"color": T.TEXT})
                        solara.Div(children=[f"GRID: {snap.width}×{snap.height}"], style={"color": T.MUTED})

                # RIGHT — snug stack: CONTROLS + MISSION CONTROL + LEGEND
                with solara.Div(style={
                    "display": "flex", "flex-direction": "column",
                    "gap": "10px", "min-width": "0", "background": "transparent",
                }):
                    # 1. CONTROLS
                    with solara.Div(style=T.panel_style(padding="10px 12px")):
                        T.section_header("🎮", "CONTROLS")
                        with solara.Div(style={
                            "display": "flex", "align-items": "flex-end",
                            "justify-content": "space-between", "gap": "10px",
                            "flex-wrap": "wrap", "margin-bottom": "8px", "background": "transparent",
                        }):
                            ModeSelector(snap, on_mode)
                            SpeedSelector(snap, on_speed)
                        MissionButtons(snap, on_start, on_pause, on_resume, on_reset)
                        solara.Div(style={"height": "7px"})
                        KeyboardPilot(event_key_down=handle_keyboard_event)
                        solara.Div(style={"height": "7px"})
                        CompactControlPad(snap, on_move, on_hint)

                    # 2. MISSION CONTROL
                    with solara.Div(style=T.panel_style(padding="10px 12px")):
                        T.section_header("▥", "MISSION CONTROL")
                        Telemetry(snap, compact=True)

                    # 3. LEGEND (arranged cleanly right below Mission Control)
                    with solara.Div(style={**T.panel_style(padding="9px 12px"), "flex": "1 1 auto"}):
                        T.section_header("▤", "LEGEND")
                        Legend(compact=True)

            solara.Div(style={"height": "10px"})

            # BOTTOM 2-COLUMN STRIP: MISSION SETUP + AI DECISION PANEL
            with solara.Div(classes=["rr-bottom-grid"]):
                with solara.Div(style=T.panel_style(padding="10px 12px")):
                    T.section_header("⚙", "MISSION SETUP")
                    LevelSelector(snap, on_level)

                with solara.Div(style=T.panel_style(padding="10px 12px")):
                    T.section_header("◈", "AI DECISION PANEL")
                    AIDecisionPanel(snap, compact=True)

            solara.Div(style={"height": "10px"})

            with solara.Div(style=T.panel_style(padding="9px 12px")):
                AIConcepts()
