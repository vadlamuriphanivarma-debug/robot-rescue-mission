"""Colours, global CSS, and style helpers for the futuristic dark dashboard."""
from __future__ import annotations

import solara

# ---- palette -------------------------------------------------------------
BG = "#040812"
PANEL = "#0a1324"
PANEL_ELEV = "#070f1e"
PANEL_BORDER = "#1a3556"
PANEL_BORDER_GLOW = "#2563a8"
TEXT = "#dceaff"
MUTED = "#7c94b8"
ACCENT = "#00e5ff"
ACCENT2 = "#2979ff"

C_EMPTY = "#0b1323"
C_EMPTY_BORDER = "#16243d"
C_WALL = "#475569"
C_BUILDING = "#64748b"
C_RUBBLE = "#7d8590"
C_ROBOT = "#2563eb"
C_HUMAN = "#ff5a36"
C_HUMAN_DONE = "#22e07a"
C_SAFE = "#16a34a"
C_PATH_RESCUE = "#ffd400"
C_PATH_RETURN = "#b6ff00"
C_CLOSED = "#5bb8ea"       # light blue: explored / CLOSED
C_OPEN = "#12506b"         # frontier / OPEN (cyan outline)
C_TARGET = "#ffffff"

STATE_COLORS = {
    "READY": "#8aa0c0", "RESET": "#8aa0c0", "RUNNING": "#00e5ff",
    "RESCUING": "#ffb020", "RETURNING": "#b6ff00", "PAUSED": "#c084fc",
    "COMPLETED": "#22e07a", "FAILED": "#ff4444",
}

FONT = "'Segoe UI', 'Inter', 'Roboto', 'Helvetica Neue', Arial, sans-serif"
MONO = "'Consolas', 'JetBrains Mono', 'SFMono-Regular', 'Menlo', monospace"

# Forces Vuetify 3 / Solara 1.64 to stay dark everywhere (eliminates white v-sheet / v-application boxes).
GLOBAL_CSS = """
html, body, #app, .v-application, .v-application--wrap, .v-application__wrap,
.v-main, .v-main__wrap {
    background: #040812 !important;
    background-color: #040812 !important;
    color: #dceaff !important;
    font-family: 'Segoe UI', 'Inter', 'Roboto', 'Helvetica Neue', Arial, sans-serif !important;
    margin: 0 !important;
}

.rr-root .v-sheet,
.rr-root .solara-content-main {
    background: transparent !important;
    background-color: transparent !important;
    color: #dceaff !important;
}

.rr-root {
    min-height: 100vh;
    background: radial-gradient(circle at 18% 0%, #0b1c38 0%, #040812 52%) !important;
    color: #dceaff;
    padding: 8px 12px 32px 12px;
    box-sizing: border-box;
}

.rr-shell {
    width: 100%;
    max-width: 1220px;
    margin: 0 auto;
    box-sizing: border-box;
}

.rr-main-grid {
    display: grid;
    grid-template-columns: max-content minmax(440px, 1fr);
    gap: 12px;
    align-items: stretch;
    width: 100%;
    box-sizing: border-box;
}

.rr-bottom-grid {
    display: grid;
    grid-template-columns: minmax(320px, 0.92fr) minmax(360px, 1.08fr);
    gap: 12px;
    align-items: start;
    width: 100%;
    box-sizing: border-box;
}

.rr-legend-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 6px 10px;
    width: 100%;
}

.rr-stat-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 7px;
    width: 100%;
}

.rr-root .v-btn {
    letter-spacing: 0.9px !important;
    font-weight: 700 !important;
    text-transform: uppercase !important;
    box-shadow: none !important;
}

.rr-root .v-btn--variant-outlined {
    border-color: #244872 !important;
    color: #b7d2f7 !important;
    background: #071122 !important;
}

.rr-root .v-btn--variant-outlined:hover {
    border-color: #00e5ff !important;
    color: #00e5ff !important;
    background: #0b1c36 !important;
}

.rr-root .v-btn:disabled {
    opacity: 0.42 !important;
}

/* Custom sleek dark scrollbar */
::-webkit-scrollbar {
    width: 8px;
    height: 8px;
}
::-webkit-scrollbar-track {
    background: #050b18;
}
::-webkit-scrollbar-thumb {
    background: #1d3c63;
    border-radius: 4px;
}
::-webkit-scrollbar-thumb:hover {
    background: #00b8d4;
}

/* Subtle robot pulse */
@keyframes rr-robot-pulse {
    0%, 100% { box-shadow: 0 0 14px rgba(37, 99, 235, 0.95), 0 0 5px rgba(255, 255, 255, 0.65) inset; }
    50% { box-shadow: 0 0 22px rgba(0, 229, 255, 0.95), 0 0 7px rgba(255, 255, 255, 0.85) inset; }
}
.rr-robot-cell {
    animation: rr-robot-pulse 1.8s ease-in-out infinite;
}

/* Mobile / narrow laptop fallback */
@media (max-width: 1060px) {
    .rr-main-grid {
        grid-template-columns: 1fr;
    }
    .rr-bottom-grid {
        grid-template-columns: 1fr;
    }
    .rr-grid-card {
        width: 100% !important;
        display: flex;
        flex-direction: column;
        align-items: center;
    }
}
@media (max-width: 640px) {
    .rr-stat-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .rr-legend-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}
"""


def panel_style(**extra) -> dict:
    style = {
        "background": "linear-gradient(180deg, #0b1528 0%, #08101f 100%)",
        "border": f"1px solid {PANEL_BORDER}",
        "border-radius": "10px",
        "padding": "10px 12px",
        "box-shadow": "0 4px 18px rgba(0, 0, 0, 0.35), 0 0 12px rgba(0, 229, 255, 0.05)",
        "color": TEXT,
        "font-family": FONT,
        "box-sizing": "border-box",
    }
    style.update(extra)
    return style


def label(text: str, **extra):
    """Small caps caption."""
    style = {
        "font-size": "10px", "letter-spacing": "1.3px", "color": MUTED,
        "font-weight": "700", "text-transform": "uppercase", "line-height": "1.2",
        "background": "transparent",
    }
    style.update(extra)
    return solara.Div(children=[text], style=style)


def heading(text: str, **extra):
    style = {
        "font-size": "12px", "letter-spacing": "2.2px", "color": ACCENT,
        "font-weight": "800", "font-family": FONT, "line-height": "1.2",
        "text-transform": "uppercase", "background": "transparent",
    }
    style.update(extra)
    return solara.Div(children=[text], style=style)


def section_header(icon: str, title: str, right_badge: str | None = None):
    with solara.Div(style={
        "display": "flex", "align-items": "center", "justify-content": "space-between",
        "gap": "8px", "margin-bottom": "8px", "background": "transparent",
    }) as el:
        with solara.Div(style={"display": "flex", "align-items": "center", "gap": "7px", "background": "transparent"}):
            solara.Div(children=[icon], style={"font-size": "16px", "color": ACCENT, "line-height": "1"})
            heading(title)
        if right_badge:
            solara.Div(children=[right_badge], style={
                "font-size": "10px", "font-weight": "700", "letter-spacing": "1px",
                "color": TEXT, "background": "#0f203a", "border": f"1px solid {PANEL_BORDER}",
                "border-radius": "999px", "padding": "2px 8px", "white-space": "nowrap",
            })
    return el


def tile(caption: str, value: str, color: str = TEXT, mono: bool = True, compact: bool = False):
    """Telemetry tile: crisp dark card with caption + value."""
    with solara.Div(style={
        "min-width": "0", "background": "#060d1b",
        "border": f"1px solid {PANEL_BORDER}", "border-radius": "7px",
        "padding": "5px 8px" if compact else "6px 10px",
        "box-sizing": "border-box",
    }) as el:
        label(caption)
        solara.Div(children=[str(value)], style={
            "font-size": "16px" if compact else "19px",
            "font-weight": "800", "color": color,
            "font-family": MONO if mono else FONT,
            "margin-top": "2px", "line-height": "1.15",
            "text-shadow": f"0 0 8px {color}44",
            "white-space": "nowrap", "overflow": "hidden", "text-overflow": "ellipsis",
        })
    return el
