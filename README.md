<div align="center">

# 🤖 Robot Rescue Mission

### *Autonomous Emergency Response — An Interactive Agentic AI & A\* Path Planning Game*

[![Live Demo](https://img.shields.io/badge/LIVE%20DEMO-Play%20Now-00e5ff?style=for-the-badge&logo=render&logoColor=white)](https://robot-rescue-mission.onrender.com)
[![GitHub Repo](https://img.shields.io/badge/GitHub-Source%20Code-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/vadlamuriphanivarma-debug/robot-rescue-mission)

![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?style=flat-square&logo=python&logoColor=white)
![Mesa](https://img.shields.io/badge/Mesa-3.5.1-2563EB?style=flat-square)
![Solara](https://img.shields.io/badge/Solara-1.64.0-00B8D4?style=flat-square)
![Algorithm](https://img.shields.io/badge/Pathfinding-A*%20Search%20(Hand--Written)-FFD400?style=flat-square)
![Deployed on Render](https://img.shields.io/badge/Deployed%20on-Render-46E3B7?style=flat-square&logo=render&logoColor=black)

**[🎮 Play the Live Game](https://robot-rescue-mission.onrender.com)** &nbsp;·&nbsp;
[Features](#-highlights) &nbsp;·&nbsp;
[How to Play](#-how-to-play) &nbsp;·&nbsp;
[Agentic AI Concepts](#-agentic-ai-concepts-demonstrated-in-this-game) &nbsp;·&nbsp;
[Run Locally](#-install-and-run-locally)

> **⏳ First-load tip:** The live demo runs on Render's free tier, so if the app has been idle it may take **~30–60 seconds** to wake up on the first visit. Please give it a moment!

</div>

---

## 🌟 Overview

**Robot Rescue Mission** is a fully playable, browser-based autonomous rescue simulation built with **Python**, **Mesa**, and **Solara**. A rescue robot must locate trapped humans across damaged city grids, navigate around walls, buildings, and rubble, carry each victim safely back to the rescue zone, and complete the mission before time runs out.

You can **pilot the robot yourself** using keyboard or on-screen controls, or switch to **`AI AUTONOMOUS`** mode and watch a goal-based agent perceive the world, compare victim costs, run **hand-written A\* search**, plan optimal routes, execute step by step, and replan after every rescue.

| Layer | Technology | Responsibility |
|---|---|---|
| **Simulation** | **Mesa 3.x** | `RobotAgent`, `VictimAgent`, `ObstacleAgent`, `SafeZoneAgent`, grid world & agent coordinates |
| **Intelligence** | **A\*** (hand-written in `ai/astar.py`) | Optimal `robot → human` and `human → safe zone` route planning with Manhattan heuristic |
| **User Interface** | **Solara 1.64.0** + `KeyboardPilot.vue` | Responsive dark mission-control UI, live grid, controls, telemetry, overlays & global keyboard input |
| **Deployment** | **Render** | Persistent Python WebSocket server hosting the live interactive app |

---

## ✨ Highlights

- **Dual Play Modes:** Switch seamlessly between **`MANUAL PILOT`** and **`AI AUTONOMOUS`** right inside the Controls panel.
- **Hand-Written A\* Search:** Real binary-heap priority queue (`f = g + h`), `OPEN`/`CLOSED` visualization, live cost comparison across all waiting victims, and step-by-step search replay.
- **9 Solvable-by-Construction Levels:** Progress from `15×15` (`EASY`) to dense `20×20` mazes (`MEDIUM` & `HARD`) with up to 5 victims and tighter timers.
- **Sleek Mission-Control Dashboard:** Compact dark dashboard with tight side-by-side grid layout, live telemetry tiles, AI Decision Panel, mission log, pulsing robot indicator, and color-coded legend.
- **Responsive Controls:** Global keyboard listener supporting **Arrow keys**, **WASD**, **Space** (pause/resume), **R** (reset), plus an inline mouse/touch **D-Pad** and **`A* HINT`** overlay.
- **Render-Safe Real-Time Loop:** Thread-safe `_RenderGate` backpressure and cached A\* overlays keep even dense `20×20` autonomous missions (Levels 5–9) smooth and crash-free.

---

## 🎮 How to Play

1. **Try it live:** Open **[robot-rescue-mission.onrender.com](https://robot-rescue-mission.onrender.com)** (or run it locally below).
2. **Select a level:** Choose **EASY (1–3)**, **MEDIUM (4–6)**, or **HARD (7–9)**.
3. **Pick a mode:**
   - **🕹️ `MANUAL PILOT`** — Move one cell at a time using:
     - **Keyboard:** `↑ ↓ ← →` or `W A S D` (works immediately without clicking inside the grid!)
     - **Shortcuts:** `Space` to Pause / Resume, `R` to Reset
     - **Mouse / Touch:** Inline **D-Pad** (`← ↑ ↓ →`)
     - Toggle **`A* HINT`** ON/OFF to preview optimal routes in real time.
     - Stepping onto a human picks them up automatically; stepping into the green safe zone while carrying delivers them.
   - **🤖 `AI AUTONOMOUS`** — Select a speed (**`SLOW`**, **`NORMAL`**, or **`FAST`**) and click **`START MISSION`** to watch the AI evaluate targets, search, plan, pick up, deliver, and replan autonomously.
4. Use **`PAUSE`**, **`RESUME`**, and **`RESET`** at any time.
5. Rescue **all humans before `TIME LEFT` hits `00:00`**!

### Reading the Grid

| Color / Symbol | Meaning |
|---|---|
| Blue **`R`** (`R+n` when carrying) | Rescue robot |
| Orange-Red **`H1`–`H5`** (white ring = target) | Trapped human waiting for rescue |
| Green **`✚`** (`✔` = delivered) | Safe zone (`3×3` base) |
| Grey **`▦` `█` `▒`** | Building / wall / rubble obstacle |
| **Yellow / Cyan / Magenta / Orange / Lime `→`** | Live A\* path overlays for each waiting human |
| **Lime `→`** | A\* return path (`human → safe zone`, computed fresh after pickup) |
| Light blue | A\* **`CLOSED`** set (explored nodes) |
| Dark teal (cyan border) | A\* **`OPEN`** set (frontier) |

### Mission States
`READY` · `RUNNING` · `PAUSED` · `RESCUING` · `RETURNING` · `COMPLETED` · `FAILED` · `RESET`

---

## 🧠 Agentic AI Concepts Demonstrated in This Game

### What Is Agentic AI?

**Agentic AI** describes a system that works toward a goal by continuously **observing its environment**, **deciding what to do next**, **planning a sequence of actions**, **acting**, and **using feedback from the new state** to guide its next step — rather than waiting for a human to micromanage every single move.

An agentic loop typically combines:

1. **Goal** — a clear target outcome to accomplish.
2. **Perception / Sensing** — reading relevant state from the environment.
3. **Reasoning & Decision-Making** — evaluating options and picking the best next objective.
4. **Planning** — computing a valid sequence of actions toward the chosen goal.
5. **Action Execution** — performing actions step by step in the environment.
6. **Feedback & Replanning** — observing what changed and adapting until the goal is achieved.

### What You Can Learn About Agentic AI Through This Game

Whether you are studying AI coursework, preparing for a viva/interview, or exploring autonomous agents for the first time, this game lets you **see each core concept happen live on screen**:

| Agentic AI Concept | How You See & Learn It in This Game |
|---|---|
| **Goal Definition** | Rescue every waiting human and deliver each to the safe zone before time runs out. |
| **Environment & State Space** | A discrete grid containing the robot, humans, obstacles, safe cells, and carrying state. |
| **Perception / Sensors** | `RobotAgent.sense()` reads robot position, waiting victims, obstacles, safe cells, and grid bounds. |
| **Goal-Based Reasoning** | `DecisionEngine` switches objectives dynamically between *rescue nearest human* and *return to safety*. |
| **Cost-Based Target Selection** | Runs A\* to every waiting human and compares **real obstacle-aware path costs** (not just straight-line distance). |
| **Planning (A\* Search)** | `PathPlanner` invokes hand-written A\* to compute shortest collision-free paths. |
| **Step-by-Step Action** | `RobotAgent.move_to()` executes exactly one valid adjacent move per tick — never teleporting. |
| **Feedback & Replanning** | After every pickup, delivery, or move, the controller checks world state and triggers a fresh A\* plan. |
| **Performance Measurement** | Tracked live via rescued count, score, efficiency bonus, moves, invalid moves, time left, and explored nodes. |

### The Autonomous Decision Cycle

```mermaid
flowchart TD
    A["World State / Start"] --> B["Sense Environment (Robot, Victims, Obstacles, Safe Zone)"]
    B --> C{"Carrying a Victim?"}
    C -- "No" --> D["Run A* to Every Waiting Victim"]
    D --> E["Pick Lowest-Cost Reachable Victim"]
    E --> F["Plan Route to Victim (A*)"]
    C -- "Yes" --> G["Plan New Route to Safe Zone (A*)"]
    F --> H["Execute One Adjacent Move"]
    G --> H
    H --> I{"State Check"}
    I -- "Reached Victim" --> J["Pick Up Victim & Update Goal"]
    I -- "Reached Safe Zone" --> K["Deliver Victim & Score Points"]
    I -- "Still Moving" --> H
    J --> B
    K --> L{"All Victims Delivered?"}
    L -- "No" --> B
    L -- "Yes" --> M["MISSION COMPLETE (+ Time Bonus)"]
```

### Example: One Autonomous Rescue Cycle

1. The robot senses its position and all waiting victims (`H1`, `H2`, `H3`, ...).
2. `DecisionEngine` computes an A\* route to each waiting victim and picks the **lowest real path cost** (so a human behind a wall isn't mistakenly treated as closer than one with a clear corridor).
3. The A\* search replay highlights `OPEN` and `CLOSED` cells so you can watch how the heuristic guides exploration.
4. The robot moves one cell at a time along the optimal path around obstacles.
5. On reaching the victim, it switches its goal to **`RETURN TO SAFE ZONE`** and executes a **new** A\* search back to the safe base.
6. Upon delivery, it scores points, marks the victim `DELIVERED`, re-evaluates the remaining victims, and repeats until the mission completes.

### Why A\* Works So Well Here

The hand-written A\* implementation in `ai/astar.py` prioritizes nodes using:

$$f(n) = g(n) + h(n)$$

- **`g(n)`** — exact number of steps taken so far from the start cell.
- **`h(n)`** — Manhattan distance heuristic (`|x₁ - x₂| + |y₁ - y₂|`) to the nearest goal cell.
- **`f(n)`** — estimated total cost of the route passing through cell `n`.

Because every move costs `1` and the grid is 4-connected (up/down/left/right), Manhattan distance is **admissible** (it never overestimates the true cost), so A\* is guaranteed to find an **optimal obstacle-avoiding path** whenever one exists.

- **UI Metrics:** `PATH LENGTH` = moves = `len(path) - 1` = `PATH COST` · `NODES EXPLORED` = size of the `CLOSED` set.

### PEAS Description (Academic Reference)

| Component | Description |
|---|---|
| **Performance** | Rescue all humans, minimize time, minimize path cost, avoid obstacles & invalid moves |
| **Environment** | Discrete `15×15` / `20×20` grid with obstacles, trapped victims, and a `3×3` safe zone |
| **Actuators** | 4-directional adjacent movement, human pickup, human delivery |
| **Sensors** | Robot position, human positions & statuses, obstacle map, safe-zone cells, grid dimensions |

**Environment properties:** Fully observable · Single-agent · Deterministic · Sequential · Static (except countdown timer) · Discrete.

### Honest Scope Note

This project is an **educational, goal-based autonomous-agent simulation**. It intentionally uses classic search and rule-based decision-making rather than LLMs or reinforcement learning:
- Decision policy is goal-based / rule-based (no LLM API calls).
- Planning uses deterministic A\* search (not a trained ML model).
- The grid map is fully observable inside the simulation.
- No persistent cross-session memory, tool-calling LLM workflows, or physical robot hardware integration.

### What I Learned About Agentic AI by Building This Project

Building **Robot Rescue Mission** from scratch turned abstract AI theory into something visual, testable, and interactive:

- **Autonomy is a loop, not a single answer:** Generating one path isn't enough — real agency requires sensing state, acting, checking outcomes, and replanning when goals change (like switching from rescue to return-to-base).
- **Separate reasoning from planning and execution:** Keeping `DecisionEngine` (what goal to pursue), `PathPlanner` / `astar.py` (how to get there), and `RobotAgent` (taking one safe step in Mesa) decoupled makes the system far easier to understand, test, and extend.
- **Measure true cost, not shortcuts:** Comparing real A\* path costs instead of straight-line Manhattan distance prevents poor target choices around walls and barrier corridors.
- **Make AI decisions observable:** Visualizing `OPEN`/`CLOSED` search sets, candidate costs, expanded nodes (`g`, `h`, `f`), and live mission logs makes an agent's reasoning transparent and debuggable.
- **Real-world engineering matters for agents:** Designing a responsive UI loop with render backpressure (`_RenderGate`), cached A\* overlays, keyboard capture, and deterministic solvability validation taught me how production reliability interacts with autonomous loops.

> **Key Takeaway:** Agentic AI is not just about producing an output once — it is about **pursuing an objective through decisions, plans, actions, and continuous feedback** until the goal is achieved or a stopping condition is reached.

---

## 🗺️ Levels (All Proven Solvable by A\*)

| # | Difficulty | Name | Grid | Humans | Time Limit | Obstacles |
|---|---|---|---|---|---|---|
| 1 | EASY | Training Yard | `15×15` | 3 | 120 s | 34 |
| 2 | EASY | Debris Field | `15×15` | 3 | 120 s | 68 |
| 3 | EASY | Harbor Gate | `15×15` | 3 | 120 s | 77 |
| 4 | MEDIUM | City Block | `20×20` | 4 | 100 s | 94 |
| 5 | MEDIUM | Collapsed Mall | `20×20` | 4 | 100 s | 126 |
| 6 | MEDIUM | Industrial Zone | `20×20` | 4 | 100 s | 138 |
| 7 | HARD | Maze District | `20×20` | 5 | 75 s | 150 |
| 8 | HARD | Ruined Metropolis | `20×20` | 5 | 75 s | 161 |
| 9 | HARD | Ground Zero | `20×20` | 5 | 75 s | 165 |

`game/levels.py` validates every generated map using A\* to guarantee that the robot can reach every victim, every victim can reach the safe zone, no object overlaps an obstacle, and total route length fits inside the timer.

## 🏆 Scoring

| Event | Points |
|---|---|
| Human picked up | `+100` |
| Human delivered to safe zone | `+100` |
| Path efficiency (per leg, up to) | `+50` (`-5` per move above optimal A\* cost) |
| Blocked / invalid move | `-5` |
| Time remaining on completion | `+2` per second |

---

## 📁 Project Structure

```text
robot_rescue_mission/
├── app.py                        # Solara entry point, layout, _RenderGate, ticker & keyboard handler
├── requirements.txt              # Pinned Python dependencies (Solara, Mesa, etc.)
├── RUN_ROBOT_RESCUE_MISSION.bat  # One-click Windows launcher
├── README.md                     # Project docs & Agentic AI guide
├── self_test.py                  # 177 logic checks (levels, A*, AI loop, timer, pause, reset)
├── control_test.py               # 33 manual-control & obstacle checks
├── ui_smoke_test.py              # Headless Solara component-tree smoke test
├── keyboard_test.py              # Keyboard callback & optional Edge CDP test
├── model/
│   ├── rescue_model.py           # Mesa MultiGrid world & step coordination
│   ├── robot_agent.py            # RobotAgent: sense(), move_to(), pick_up(), drop_off()
│   ├── victim_agent.py           # VictimAgent states: WAITING / RESCUED / DELIVERED
│   └── obstacle_agent.py         # Obstacles & SafeZoneAgent
├── ai/
│   ├── astar.py                  # Hand-written A* search (heap, Manhattan h, OPEN/CLOSED events)
│   ├── path_planner.py           # Connects RescueModel to A*
│   └── decision_engine.py        # Objective & lowest-cost victim selection
├── game/
│   ├── game_controller.py        # Single source of truth, immutable GameSnapshot & A* overlay cache
│   ├── levels.py                 # Deterministic generator & A* solvability validator (9 levels)
│   ├── scoring.py                # Points, efficiency bonus & penalties
│   └── timer.py                  # Countdown clock
└── ui/
    ├── game_board.py             # Solara grid cells, path overlays & status modals
    ├── controls.py               # Mode, speed, level, mission buttons & compact D-pad
    ├── dashboard.py              # Mission control telemetry, AI decision panel, legend & PEAS
    ├── KeyboardPilot.vue         # Global capture-phase Vue component (Arrows/WASD/Space/R)
    └── theme.py                  # Dark dashboard palette & global CSS
```

Dependencies flow strictly one way: `ui → game → (ai, model)`. Game logic and A\* never import the UI.

---

## 💻 Install and Run Locally

### Windows (One-Click)
1. Download or clone the repository:
   ```powershell
   git clone https://github.com/vadlamuriphanivarma-debug/robot-rescue-mission.git
   cd robot-rescue-mission
   ```
2. Double-click **`RUN_ROBOT_RESCUE_MISSION.bat`** (or run `.\RUN_ROBOT_RESCUE_MISSION.bat` in PowerShell).
3. Open **http://127.0.0.1:8765** in your browser. Press `Ctrl+C` in the terminal to stop.

### Manual Setup (Windows / macOS / Linux)
```powershell
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
python -m solara run app.py --host 127.0.0.1 --port 8765
```

> If PowerShell blocks `activate`, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first (current terminal only).
> Python **3.11 or 3.12** is recommended. `networkx` is in `requirements.txt` only because Mesa 3.5 imports it internally — A\* is 100% hand-written.

### Running Tests
```powershell
python control_test.py     # Manual movement, collisions, pause/resume & rescue flow
python self_test.py        # Levels, A* optimality, autonomous loop, timer & reset
python ui_smoke_test.py    # Headless Solara component-tree check
```

### Troubleshooting
- **Port already in use:** `python -m solara run app.py --port 8766`
- **`ModuleNotFoundError`:** Make sure your `.venv` is active and you are inside the `robot_rescue_mission` folder.
- **Render demo feels slow initially:** The free tier sleeps when idle; wait ~30–60 seconds on the first visit, or refresh once after it wakes up.
- **Grid looks too large/small on your screen:** Use browser zoom (`Ctrl +` / `Ctrl -`).

---

## 📌 GitHub Portfolio Summary

> **Robot Rescue Mission — Agentic AI & A\* Path Planning Game**
>
> An interactive autonomous emergency-response simulation built with **Python, Mesa, and Solara**, deployed live on **Render**. Demonstrates goal-based Agentic AI: a rescue robot perceives its environment, compares reachable victims using real A\* path costs, navigates around obstacles step by step, delivers victims to safety, and replans dynamically across 9 solvable levels.
>
> **Live Demo:** https://robot-rescue-mission.onrender.com  
> **Concepts:** Agentic AI · Agent-Based Modeling · Goal-Based Agents · Perception · Reasoning · A\* Search · Manhattan Heuristic · Feedback Loops · Replanning · Reactive UI

---

<div align="center">

Built by **[vadlamuriphanivarma-debug](https://github.com/vadlamuriphanivarma-debug)** · If you enjoyed exploring the game, give the repo a ⭐!

</div>
