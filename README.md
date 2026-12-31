# ROBOT RESCUE MISSION
*Autonomous emergency response - an academic AI project*

A fully playable rescue game. A robot must find humans in a damaged city, carry them one by one to the
safe zone and do it before the clock runs out.

| Layer | Technology | Responsibility |
|-------|-----------|----------------|
| Simulation | **Mesa 3.x** | `RobotAgent`, `VictimAgent`, `ObstacleAgent`, `SafeZoneAgent`, grid, positions |
| Intelligence | **A\*** (hand-written, `ai/astar.py`) | robot -> human and human -> safe-zone route planning |
| User interface | **Solara** (100 %) | grid, dashboard, buttons, selectors, timers, win/lose screens |

No Pygame, Tkinter, Streamlit, Flask, React, HTML canvas or custom JavaScript is used. Every visible
element (each grid cell included) is a Solara component and every changing value comes from the real game state.

---------------------------------------------------------------------------------------------------

## 1. Install and run (Windows / PowerShell)

```powershell
python -m venv .venv

.\.venv\Scripts\activate

pip install -r requirements.txt

python control_test.py

python self_test.py

python -m solara run app.py
```

Then open **http://localhost:8765**

If PowerShell blocks `activate` (execution policy), run this first (affects only the current window):

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Linux / macOS: `source .venv/bin/activate` instead of the `.\.venv\Scripts\activate` line.
Python 3.11 or 3.12 is recommended. The Windows launcher prefers Python 3.12.

Optional extra check (renders the real Solara page headlessly and clicks the real buttons):

```powershell
python ui_smoke_test.py
```

> `networkx` is listed in `requirements.txt` only because Mesa 3.5 imports it internally.
> It is **not** used for pathfinding - A\* is implemented by hand.

---------------------------------------------------------------------------------------------------

## 2. How to play

1. Choose a **difficulty / level** (EASY 1-3, MEDIUM 4-6, HARD 7-9).
2. Choose a **mode**:
   * **MANUAL PILOT** - click the on-screen pad **[↑] [←] [→] [↓]**. Each click moves the robot exactly one
     cell. Walls, obstacles and the grid border block the move (status message + small penalty).
     Walking onto a human picks them up; walking into the safe zone while carrying delivers them.
     Tick *Show A\* hint route* to see the optimal route the AI would take.
   * **AI AUTONOMOUS** - press **START MISSION** and watch the AI search, plan and rescue. Choose
     SLOW / NORMAL / FAST. **PAUSE**, **RESUME** and **RESET** work at any time.
3. The first manual move starts the mission clock automatically; in AI mode press START MISSION.
4. Deliver every human before **TIME REMAINING** reaches 00:00.

### Reading the grid

| Colour / symbol | Meaning |
|---|---|
| blue **R** (R+2 = carrying human 2) | robot |
| red-orange **H1, H2 ...** (white ring) | human (the ring marks the current target) |
| green ✚ (✔ = delivered) | safe zone (3x3 base, the robot starts inside it) |
| grey ▦ █ ▒ | building / wall / rubble (obstacles) |
| dark teal with cyan border | A* **OPEN** list (frontier) |
| light blue | A* **CLOSED** list (explored nodes) |
| **yellow** arrows | final A* path *robot -> human* |
| **lime** arrows | final A* path *human -> safe zone* (computed again after pick-up) |

### Mission states
`READY`, `RUNNING`, `PAUSED`, `RESCUING`, `RETURNING`, `COMPLETED`, `FAILED`, `RESET` (always shown in the panel).

---------------------------------------------------------------------------------------------------

## 3. The AI loop

```
IF robot is not carrying a human:
    run A* robot -> every waiting human, choose the cheapest reachable one   (find_next_target)
    plan_path_to_human()  -> search replay -> yellow path -> move cell by cell
    on arrival: pickup_human()  -> objective becomes "RETURN TO SAFE ZONE"
IF robot is carrying a human:
    plan_path_to_safe_zone()  (a NEW A* run) -> search replay -> lime path -> move cell by cell
    on arrival: deliver_human() -> score, DELIVERED, choose next human
IF all humans are delivered: MISSION COMPLETE (+ time bonus)
```

### A\* details (`ai/astar.py`)
* OPEN list = binary heap ordered by `f = g + h`, CLOSED set, g-cost dictionary, parent dictionary.
* `h(n)` = Manhattan distance `|x1-x2| + |y1-y2|` (to the nearest goal cell when there are several).
* 4-directional movement (up, down, left, right), boundary and obstacle checks, path reconstruction.
* **Conventions used everywhere in the UI:**
  `PATH LENGTH` = number of moves = `len(path) - 1` = `PATH COST` (every step costs 1);
  `NODES EXPLORED` = size of the CLOSED set.
* The search is computed in one go and then **replayed** over a few frames so that you can watch the
  OPEN / CLOSED cells grow. The numbers on screen during the replay are the nodes revealed so far and end
  at the true total.
* To choose the nearest human the AI runs A\* to each waiting human and compares real path costs
  (shown in the *AI Decision Panel*).

### Movement
The robot never teleports. `RobotAgent.move_to` only accepts an adjacent, free, in-bounds cell. In AI mode
`RescueModel.step()` (Mesa) makes the robot follow its planned route exactly one cell per AI step.

---------------------------------------------------------------------------------------------------

## 4. Levels (all generated deterministically and proven solvable)

| # | Difficulty | Name | Grid | Humans | Time | Obstacle cells |
|---|-----------|------|------|--------|------|----------------|
| 1 | EASY | Training Yard | 15x15 | 3 | 120 s | 34 |
| 2 | EASY | Debris Field | 15x15 | 3 | 120 s | 68 |
| 3 | EASY | Harbor Gate | 15x15 | 3 | 120 s | 77 |
| 4 | MEDIUM | City Block | 20x20 | 4 | 100 s | 94 |
| 5 | MEDIUM | Collapsed Mall | 20x20 | 4 | 100 s | 126 |
| 6 | MEDIUM | Industrial Zone | 20x20 | 4 | 100 s | 138 |
| 7 | HARD | Maze District | 20x20 | 5 | 75 s | 150 |
| 8 | HARD | Ruined Metropolis | 20x20 | 5 | 75 s | 161 |
| 9 | HARD | Ground Zero | 20x20 | 5 | 75 s | 165 |

Every map has buildings, barrier walls with gaps (blocked corridors) and rubble; harder levels have more
obstacles, more humans, a different safe-zone position, forced detours and less time. `game/levels.py`
rejects any candidate map unless A\* proves **robot -> every human** and **every human -> safe zone**, nothing
sits inside an obstacle, objects are unique, and the total distance fits the timer.

## 5. Score

| Event | Points |
|---|---|
| human picked up | +100 |
| human delivered | +100 |
| path efficiency (each leg, up to) | +50 (minus 5 per move above the A\* optimum) |
| blocked / invalid move | -5 |
| time remaining when the mission is completed | +2 per second |

---------------------------------------------------------------------------------------------------

## 6. Project structure

```
robot_rescue_mission/
├── app.py                 Solara entry point (Page component, reactive state, ticker thread)
├── requirements.txt
├── README.md
├── self_test.py           logic tests: levels, A*, AI mission, timer, pause, reset, level select
├── control_test.py        manual-control tests
├── ui_smoke_test.py       (extra) headless Solara render + button clicks
├── model/                 Mesa: rescue_model.py, robot_agent.py, victim_agent.py, obstacle_agent.py
├── ai/                    astar.py, path_planner.py, decision_engine.py
├── game/                  game_controller.py, levels.py, scoring.py, timer.py
└── ui/                    game_board.py, controls.py, dashboard.py, theme.py   (Solara only)
```

Dependencies flow one way: `ui -> game -> (ai, model) `; the AI and game logic never import the UI.

### Solara reactive design
`GameController` is the single source of truth. After every action or timer/AI tick it publishes a new
immutable `GameSnapshot` into a Solara reactive value (`solara.use_reactive`), which re-renders the board,
telemetry and buttons. A background ticker (`solara.use_thread`) advances the countdown and the AI one
step at a time, so the UI never blocks.

---------------------------------------------------------------------------------------------------

## 7. Included tests and verification

The repository includes automated checks for the game logic, manual controls and Solara UI:

- `self_test.py` checks level data, A* route validity and optimality, autonomous mission behaviour, timer and mission states.
- `control_test.py` checks manual movement, obstacles, invalid moves, pause/resume and manual rescue flow.
- `ui_smoke_test.py` renders the Solara component tree and exercises UI controls headlessly.
- `keyboard_test.py` contains keyboard callback and browser automation checks. Its browser automation section is Windows/Edge-specific and requires the optional test dependencies and browser setup.

These test files are provided for local verification. Run them in your own environment and use their actual output as the test result; this repository update does not claim that every test was executed successfully on every operating system.

## 8. Troubleshooting
* *Port busy*: `python -m solara run app.py --port 8766`.
* *`ModuleNotFoundError`*: run the commands from inside the `robot_rescue_mission` folder with the venv active.
* *Grid looks too big/small*: use the browser zoom (Ctrl + / Ctrl -).

---

## 9. Agentic AI concepts demonstrated in this game

### What does Agentic AI mean?

Agentic AI describes an AI system that can work toward a goal by observing its environment, deciding what to do, taking actions, and using the resulting state to decide what to do next. Instead of responding to every move only as a fixed user command, an autonomous agent can select and execute a sequence of actions to achieve an objective.

An agentic system commonly involves:

1. **Goal** – a clearly defined outcome the agent is trying to achieve.
2. **Perception / sensing** – gathering relevant information about the current environment.
3. **Reasoning and decision-making** – evaluating possible actions or targets.
4. **Planning** – creating a sequence of actions to reach the selected goal.
5. **Action** – carrying out the plan in the environment.
6. **Feedback** – observing the updated environment and deciding what to do next.

### How Robot Rescue Mission demonstrates these ideas

The autonomous rescue robot is the main goal-directed agent. It operates inside a grid-based environment represented by Mesa.

| Agentic AI concept | Implementation in this project |
|---|---|
| Goal definition | Rescue every waiting human and deliver each one to the safe zone before time expires. |
| Environment | A grid containing the robot, victims, obstacles and safe-zone cells. |
| Perception | `RobotAgent.sense()` provides the robot's position and waiting victims to the decision engine. |
| Reasoning | `DecisionEngine` checks the robot's current objective and evaluates reachable victims. |
| Target selection | A* is run for each waiting victim; the reachable victim with the lowest route cost is selected. |
| Planning | `PathPlanner` calls the hand-written A* implementation to create a route. |
| Action | The robot follows the route one adjacent grid cell at a time through the Mesa simulation. |
| Feedback | After movement, pickup or delivery, the controller checks the new state and selects the next objective. |
| Goal completion | The mission ends successfully when every victim has been delivered, or fails when the timer expires. |

### The autonomous decision cycle

```text
              START / CURRENT WORLD STATE
                         |
                         v
              SENSE THE ENVIRONMENT
        Robot position + waiting victims + map
                         |
                         v
                CHECK CURRENT GOAL
                         |
             +-----------+-----------+
             |                       |
       Carrying a victim?        Not carrying?
             |                       |
             v                       v
      PLAN ROUTE HOME          EVALUATE VICTIMS
       using A*                using A* for each
             |                       |
             |                       v
             |                SELECT LOWEST-COST
             |                 REACHABLE VICTIM
             |                       |
             |                       v
             |                 PLAN ROUTE TO IT
             |                       |
             +-----------+-----------+
                         |
                         v
                EXECUTE ONE MOVE
                         |
                         v
              CHECK THE NEW STATE
              /                 \
        Victim reached?       Safe zone reached?
              |                      |
              v                      v
        PICK UP VICTIM          DELIVER VICTIM
              |                      |
              +----------+-----------+
                         |
                         v
              UPDATE GOAL / REPLAN
                         |
              All victims delivered?
                    /       \
                  No         Yes
                  |           |
                  +-- LOOP    v
                         MISSION COMPLETE
```

### Example: one autonomous rescue

1. The robot starts at its initial position and senses the waiting victims.
2. The decision engine asks the path planner to calculate an A* route to each reachable victim.
3. It compares the actual A* path costs and chooses the lowest-cost reachable victim. This is more meaningful than choosing only by straight-line distance.
4. The robot follows the selected route, one cell at a time, without crossing obstacles.
5. When it reaches the victim, it picks the victim up and changes its objective to returning to safety.
6. The planner runs A* again, this time toward the safe-zone cells.
7. After delivery, the robot senses the updated state and chooses another waiting victim.
8. The cycle repeats until all victims are delivered or the time limit is reached.

### Why A* is important

The project uses the evaluation function:

\[
f(n) = g(n) + h(n)
\]

- `g(n)` is the cost already travelled from the starting cell.
- `h(n)` is the estimated remaining cost, calculated using Manhattan distance.
- `f(n)` is the estimated total cost of a route through the candidate cell.

The algorithm maintains an OPEN priority queue and a CLOSED set, checks four-directional neighbours, avoids blocked cells and reconstructs the route using parent links. Since every move has a cost of one and Manhattan distance is admissible for this four-directional grid, A* finds an optimal path for the modeled map.

### Where the agentic behaviour lives in the code

| File | Responsibility |
|---|---|
| `model/robot_agent.py` | Robot agent, movement, carrying a victim and sensing the environment. |
| `model/victim_agent.py` | Victim agent and its waiting, rescued and delivered states. |
| `model/obstacle_agent.py` | Obstacle and safe-zone simulation objects. |
| `model/rescue_model.py` | Mesa environment, grid and agent coordination. |
| `ai/decision_engine.py` | Objective selection and next-victim decision. |
| `ai/path_planner.py` | Connects the game world to A* route planning. |
| `ai/astar.py` | Hand-written A* search algorithm. |
| `game/game_controller.py` | Mission state, autonomous execution, pickup, delivery, timer and replanning. |
| `app.py` and `ui/` | Solara interface, controls, visual search and mission feedback. |

### What kind of Agentic AI is this?

This project is an **educational, goal-based autonomous-agent simulation**. Its agentic characteristics are the repeated perception–decision–planning–action–feedback cycle, autonomous target selection, execution and replanning after important state changes.

It is important to describe the scope accurately:

- The autonomous policy is rule-based / goal-based; it does not use an LLM.
- A* is a search-based planning algorithm; it is not a machine-learning model.
- The map is known to the agent in the current simulation.
- The project does not currently implement persistent memory, tool-calling LLM agents, reinforcement learning or real robot sensor integration.
- The game demonstrates foundational agentic AI principles, but it is not a production emergency-response system.

### What I learned about Agentic AI by building this game

Building this project provided practical experience with:

- Modeling an autonomous agent and its environment.
- Converting a broad task into measurable goals and sub-goals.
- Using perception to obtain the information needed for a decision.
- Comparing candidate goals using path costs.
- Separating decision-making from path planning and execution.
- Using A* to plan obstacle-aware routes.
- Executing plans step by step and checking the resulting state.
- Replanning when the robot picks up or delivers a victim.
- Representing agent and environment states explicitly.
- Measuring autonomous performance using rescue count, score, moves, time and explored nodes.
- Understanding why autonomy requires a feedback loop, not just a one-time path calculation.

**Key takeaway:** Agentic AI is not only about generating an answer. It is about working toward an objective through decisions and actions, observing the outcome, and continuing until the goal is achieved or a stopping condition is reached. Robot Rescue Mission makes this cycle visible in an interactive simulation.

---

## 10. Run and test from Visual Studio Code

1. Extract the ZIP file to a normal writable folder, for example `Documents\RobotRescueMission`.
2. Open **Visual Studio Code → File → Open Folder** and select the `robot_rescue_mission` folder (the folder containing `app.py` and `requirements.txt`).
3. Install the Microsoft **Python** extension in VS Code if it is not already installed.
4. Open the integrated terminal using **Terminal → New Terminal**.
5. Run the launcher by entering:

   ```powershell
   .\RUN_ROBOT_RESCUE_MISSION.bat
   ```

   The launcher prefers Python 3.12, creates `.venv`, installs `requirements.txt`, and starts the local Solara server.

6. Open **http://127.0.0.1:8765** in your browser. Keep the terminal window running while you play.
7. To stop the server, return to the terminal and press **Ctrl+C**.

### Manual VS Code setup (if you do not want to use the BAT file)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m solara run app.py --host 127.0.0.1 --port 8765
```

If the `py` launcher is unavailable, use `python` in place of `py -3.12` only after confirming that it points to a compatible Python version.

### Run the automated checks

Open a second VS Code terminal while the game server is stopped, then run:

```powershell
.\.venv\Scripts\python.exe control_test.py
.\.venv\Scripts\python.exe self_test.py
.\.venv\Scripts\python.exe ui_smoke_test.py
```

The UI smoke test is an additional headless component-tree test. It is not a substitute for opening the game in a browser and checking the interface manually.

---

## 11. GitHub portfolio description

**Robot Rescue Mission — Agent-Based Modeling & Agentic AI Concepts**

An interactive Python rescue simulation built with Mesa and Solara. The project demonstrates goal-based autonomous decision-making: a robot senses its environment, evaluates reachable victims, selects a target using A* path costs, navigates around obstacles, delivers victims to a safe zone, and replans after each delivery. The game includes manual and autonomous modes, nine difficulty levels, visual A* search, mission telemetry and performance scoring.

**Concepts demonstrated:** Agent-based modeling, autonomous agents, perception, goal-based reasoning, target selection, heuristic search, path planning, action execution, feedback loops and replanning.

**Technology:** Python, Mesa, Solara, A* pathfinding, Manhattan-distance heuristic.
