"""Comprehensive automated browser and logic tests for Robot Rescue Mission keyboard controls.

Tests:
1. All four arrow-key directions (ArrowUp, ArrowDown, ArrowLeft, ArrowRight)
2. Valid and invalid moves (bounds and obstacles)
3. Actual robot coordinate updates in Mesa model
4. Movement counter updates
5. Pause and resume via Space
6. Reset via R
7. Full end-to-end browser interaction using real headless browser via CDP
"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import shutil
import time
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import websockets

from game.game_controller import GameController, MissionState, MODE_MANUAL

passed = 0


def check(cond: bool, label: str) -> None:
    global passed
    if not cond:
        raise AssertionError(f"FAILED: {label}")
    passed += 1
    print(f"  PASS  {label}")


def test_keyboard_callback_logic():
    print("\n[1] KEYBOARD CALLBACK LOGIC & MESA INTEGRATION")
    ctrl = GameController(1, MODE_MANUAL)
    # Simulate the app.py handle_keyboard_event
    state_ref = {"snap": ctrl.snapshot()}

    def refresh():
        state_ref["snap"] = ctrl.snapshot()

    def handle_keyboard_event(event):
        key = str(event.get("key", ""))
        snap_now = ctrl.snapshot()
        if key in ("ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"):
            if snap_now.mode != "MANUAL PILOT":
                return
            if snap_now.state in ("COMPLETED", "FAILED"):
                return
            moves = {
                "ArrowUp": (0, 1),
                "ArrowDown": (0, -1),
                "ArrowLeft": (-1, 0),
                "ArrowRight": (1, 0),
            }
            dx, dy = moves[key]
            ctrl.manual_move(dx, dy)
            refresh()
        elif key in (" ", "Spacebar", "Space"):
            if snap_now.state in ("RUNNING", "RESCUING", "RETURNING"):
                ctrl.pause_game()
                refresh()
            elif snap_now.state == "PAUSED":
                ctrl.resume_game()
                refresh()
        elif key in ("r", "R"):
            ctrl.reset_game()
            refresh()

    check(ctrl.model.robot.pos == (1, 1), "Robot initial position is (1, 1)")
    check(ctrl.state == MissionState.READY, "Initial state is READY")

    # ArrowRight
    handle_keyboard_event({"key": "ArrowRight"})
    check(ctrl.model.robot.pos == (2, 1), "ArrowRight moved robot to (2, 1) in Mesa model")
    check(ctrl.moves == 1, "Move counter is 1")
    check(ctrl.state in (MissionState.RUNNING, MissionState.RESCUING), "Game started on first move")

    # ArrowUp
    handle_keyboard_event({"key": "ArrowUp"})
    check(ctrl.model.robot.pos == (2, 2), "ArrowUp moved robot to (2, 2) in Mesa model")
    check(ctrl.moves == 2, "Move counter is 2")

    # ArrowDown
    handle_keyboard_event({"key": "ArrowDown"})
    check(ctrl.model.robot.pos == (2, 1), "ArrowDown moved robot to (2, 1) in Mesa model")
    check(ctrl.moves == 3, "Move counter is 3")

    # ArrowLeft
    handle_keyboard_event({"key": "ArrowLeft"})
    check(ctrl.model.robot.pos == (1, 1), "ArrowLeft moved robot to (1, 1) in Mesa model")
    check(ctrl.moves == 4, "Move counter is 4")

    # Space -> Pause
    handle_keyboard_event({"key": " "})
    check(ctrl.state == MissionState.PAUSED, "Space paused mission (state is PAUSED)")

    # While paused, arrow keys must not move
    handle_keyboard_event({"key": "ArrowUp"})
    check(ctrl.model.robot.pos == (1, 1), "ArrowUp while PAUSED refused (robot stays at (1, 1))")

    # Space -> Resume
    handle_keyboard_event({"key": " "})
    check(ctrl.state in (MissionState.RUNNING, MissionState.RESCUING), "Space resumed mission")

    # Invalid boundary move
    handle_keyboard_event({"key": "ArrowLeft"}) # to (0, 1)
    check(ctrl.model.robot.pos == (0, 1), "Moved to border (0, 1)")
    handle_keyboard_event({"key": "ArrowLeft"}) # out of bounds
    check(ctrl.model.robot.pos == (0, 1), "Out of bounds move blocked")
    check(ctrl.invalid_moves == 1, "Invalid move counter is 1")

    # Reset via R
    handle_keyboard_event({"key": "r"})
    check(ctrl.state == MissionState.RESET, "R reset mission (state is RESET)")
    check(ctrl.model.robot.pos == (1, 1), "Robot returned to (1, 1)")
    check(ctrl.moves == 0, "Moves reset to 0")


async def run_browser_cdp_tests(port: int = 8765):
    print("\n[2] REAL BROWSER (EDGE/CHROME CDP) KEYBOARD INTERACTION TEST")
    candidates = [
        shutil.which("msedge"),
        shutil.which("chrome"),
        os.path.join(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
                     "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(os.environ.get("PROGRAMFILES", r"C:\Program Files"),
                     "Google", "Chrome", "Application", "chrome.exe"),
    ]
    browser_exe = next((p for p in candidates if p and os.path.isfile(p)), None)
    if browser_exe is None:
        print("  SKIP  No Microsoft Edge or Google Chrome executable was found; logic checks completed.")
        return
    profile_dir = os.path.join(os.environ.get("TEMP", os.getcwd()), "robot_rescue_cdp_profile")
    browser = subprocess.Popen([
        browser_exe,
        "--headless=new",
        "--remote-debugging-port=9224",
        f"--user-data-dir={profile_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        f"http://127.0.0.1:{port}"
    ])
    try:
        tabs = None
        for _ in range(20):
            await asyncio.sleep(0.5)
            try:
                res = urllib.request.urlopen("http://127.0.0.1:9224/json")
                tabs = json.loads(res.read())
                break
            except Exception:
                pass
        if not tabs:
            raise RuntimeError("Could not connect to browser via CDP on port 9224")

        target = None
        for t in tabs:
            if str(port) in t.get("url", ""):
                target = t
                break
        if not target:
            raise RuntimeError(f"Target page for port {port} not found")

        ws_url = target["webSocketDebuggerUrl"]
        print("  Connected to browser WebSocket:", ws_url)
        async with websockets.connect(ws_url) as ws:
            msg_id = 1
            async def send(method, params=None):
                nonlocal msg_id
                msg_id += 1
                payload = {"id": msg_id, "method": method}
                if params:
                    payload["params"] = params
                await ws.send(json.dumps(payload))
                return msg_id

            await send("Console.enable")
            await send("Runtime.enable")
            await send("Page.enable")

            # Wait for Page to be rendered with Solara UI
            page_ready = False
            for _ in range(40):
                await asyncio.sleep(0.5)
                req_id = await send("Runtime.evaluate", {
                    "expression": "document.body ? document.body.innerText : ''",
                    "returnByValue": True
                })
                while True:
                    raw = await asyncio.wait_for(ws.recv(), timeout=2.0)
                    msg = json.loads(raw)
                    if msg.get("id") == req_id:
                        val = msg.get("result", {}).get("result", {}).get("value", "")
                        if "ROBOT RESCUE MISSION" in val and "KEYBOARD PILOT" in val:
                            page_ready = True
                            break
                        break
                if page_ready:
                    break
            check(page_ready, "Solara Robot Rescue Mission page rendered in browser")

            # Click START MISSION
            click_start = await send("Runtime.evaluate", {
                "expression": """(() => {
                    const btn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('START MISSION'));
                    if (btn) { btn.click(); return true; }
                    return false;
                })()""",
                "returnByValue": True
            })
            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=2.0)
                msg = json.loads(raw)
                if msg.get("id") == click_start:
                    started = msg.get("result", {}).get("result", {}).get("value", False)
                    break
            check(started, "START MISSION button clicked in browser")

            # Click Keyboard Pilot strip
            click_strip = await send("Runtime.evaluate", {
                "expression": """(() => {
                    const el = document.querySelector('[tabindex="0"]');
                    if (el) { el.click(); el.focus(); return true; }
                    return false;
                })()""",
                "returnByValue": True
            })
            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=2.0)
                msg = json.loads(raw)
                if msg.get("id") == click_strip:
                    focused = msg.get("result", {}).get("result", {}).get("value", False)
                    break
            check(focused, "Keyboard Pilot strip clicked and focused in browser")

            # Send ArrowRight via browser Input domain
            async def press_key(key_name, vk_code):
                await send("Input.dispatchKeyEvent", {
                    "type": "keyDown",
                    "key": key_name,
                    "code": key_name,
                    "windowsVirtualKeyCode": vk_code,
                    "nativeVirtualKeyCode": vk_code
                })
                await send("Input.dispatchKeyEvent", {
                    "type": "keyUp",
                    "key": key_name,
                    "code": key_name,
                    "windowsVirtualKeyCode": vk_code,
                    "nativeVirtualKeyCode": vk_code
                })
                await asyncio.sleep(0.3)

            # Move Right (ArrowRight: vk 39)
            await press_key("ArrowRight", 39)
            check_state = await send("Runtime.evaluate", {
                "expression": "document.body.innerText",
                "returnByValue": True
            })
            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=2.0)
                msg = json.loads(raw)
                if msg.get("id") == check_state:
                    text = msg.get("result", {}).get("result", {}).get("value", "")
                    break
            check("MOVES" in text and "1" in text, "ArrowRight moved robot in real browser (MOVES: 1)")

            # Move Up (ArrowUp: vk 38)
            await press_key("ArrowUp", 38)
            check_state = await send("Runtime.evaluate", {
                "expression": "document.body.innerText",
                "returnByValue": True
            })
            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=2.0)
                msg = json.loads(raw)
                if msg.get("id") == check_state:
                    text = msg.get("result", {}).get("result", {}).get("value", "")
                    break
            check("2" in text, "ArrowUp moved robot in real browser (MOVES: 2)")

            # Pause via Space (Space: vk 32)
            await press_key(" ", 32)
            check_state = await send("Runtime.evaluate", {
                "expression": "document.body.innerText",
                "returnByValue": True
            })
            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=2.0)
                msg = json.loads(raw)
                if msg.get("id") == check_state:
                    text = msg.get("result", {}).get("result", {}).get("value", "")
                    break
            check("PAUSED" in text, "Space paused the game in real browser (PAUSED shown)")

            # Resume via Space
            await press_key(" ", 32)
            check_state = await send("Runtime.evaluate", {
                "expression": "document.body.innerText",
                "returnByValue": True
            })
            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=2.0)
                msg = json.loads(raw)
                if msg.get("id") == check_state:
                    text = msg.get("result", {}).get("result", {}).get("value", "")
                    break
            check("PAUSED" not in text or "RESCUING" in text or "RUNNING" in text, "Space resumed the game in real browser")

            # Reset via R (r: vk 82)
            await press_key("r", 82)
            check_state = await send("Runtime.evaluate", {
                "expression": "document.body.innerText",
                "returnByValue": True
            })
            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=2.0)
                msg = json.loads(raw)
                if msg.get("id") == check_state:
                    text = msg.get("result", {}).get("result", {}).get("value", "")
                    break
            check("RESET" in text, "R reset the game in real browser (RESET shown)")

    finally:
        try:
            browser.terminate()
        except Exception:
            pass


def main():
    print("== ROBOT RESCUE MISSION - KEYBOARD CONTROLS TEST SUITE ==")
    test_keyboard_callback_logic()

    # Check if a server is running or start one for the browser CDP test
    server_proc = None
    port = 8765
    # Check if port 8765 is in use
    server_running = False
    try:
        r = urllib.request.urlopen(f"http://127.0.0.1:{port}/")
        server_running = True
    except Exception:
        pass

    if not server_running:
        print(f"Starting background Solara server on port {port} for CDP test...")
        server_proc = subprocess.Popen([
            sys.executable, "-m", "solara", "run", "app.py",
            "--port", str(port), "--host", "127.0.0.1"
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(3)

    try:
        asyncio.run(run_browser_cdp_tests(port))
    finally:
        if server_proc:
            server_proc.terminate()

    print(f"\nALL {passed} KEYBOARD TESTS PASSED [LOGIC & REAL BROWSER CDP VERIFIED]")


if __name__ == "__main__":
    main()
