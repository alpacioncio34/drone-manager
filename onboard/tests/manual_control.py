"""Manual control of the drone with the keyboard or the mouse.

    python onboard/tests/manual_control.py
"""
import sys
import threading
import tkinter as tk
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # drone.py is one folder up

from drone import Drone

# Keyboard auto-repeat sends fake release/press pairs while a key is held down.
# A release is only considered real if no new press arrives within this time.
KEY_RELEASE_DEBOUNCE_MS = 50


class ManualControl:
    def __init__(self, root, drone):
        self.root = root
        self.drone = drone
        self.root.title("Manual Control")

        # action: (button label, keyboard key, grid row, grid column, on press, on release)
        self.actions = {
            "forward":   ("▲\nForward (W)",   "w",    0, 1, drone.move_forward,  drone.stop_moving),
            "backward":  ("▼\nBackward (S)",  "s",    2, 1, drone.move_backward, drone.stop_moving),
            "left":      ("◀\nLeft (A)",      "a",    1, 0, drone.move_left,     drone.stop_moving),
            "right":     ("▶\nRight (D)",     "d",    1, 2, drone.move_right,    drone.stop_moving),
            "yaw_left":  ("↺\nYaw left (Q)",  "q",    0, 0, drone.yaw_left,      drone.stop_moving),
            "yaw_right": ("↻\nYaw right (E)", "e",    0, 2, drone.yaw_right,     drone.stop_moving),
            "up":        ("⤒\nUp (↑)",        "up",   0, 4, drone.move_up,       drone.stop_moving),
            "down":      ("⤓\nDown (↓)",      "down", 2, 4, drone.move_down,     drone.stop_moving),
            "takeoff":   (" Takeoff",         "x",    2, 5, self.takeoff,        None),
            "land":      (" Land",            "z",    4, 5, self.land,           None),
        }
        self.key_to_action = {entry[1]: action for action, entry in self.actions.items()}

        self.active = set()          # Actions currently being held
        self.pending_releases = {}   # action -> id of the scheduled (debounced) key release
        self.buttons = {}

        self.build_ui()

        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<KeyRelease>", self.on_key_release)
        # If the window loses focus we would never see the release, so stop everything
        self.root.bind("<FocusOut>", self.release_all)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def build_ui(self):
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack()

        for action, (label, _key, row, column, _press, _release) in self.actions.items():
            button = tk.Button(frame, text=label, width=12, height=3)
            button.grid(row=row, column=column, padx=4, pady=4)
            button.bind("<ButtonPress-1>", lambda event, a=action: self.on_press(a))
            button.bind("<ButtonRelease-1>", lambda event, a=action: self.on_release(a))
            self.buttons[action] = button

        # Empty column separating the horizontal controls from the altitude ones
        frame.grid_columnconfigure(3, minsize=30)

        self.status = tk.Label(self.root, text="Idle", pady=8)
        self.status.pack()

    # ------------------------------------------------------------------
    # Press / release plumbing (shared by mouse and keyboard)
    # ------------------------------------------------------------------
    def on_press(self, action):
        if action in self.active:
            return
        self.active.add(action)
        self.buttons[action].config(relief=tk.SUNKEN)
        self.update_status()
        self.actions[action][4]()

    def on_release(self, action):
        if action not in self.active:
            return
        self.active.discard(action)
        self.buttons[action].config(relief=tk.RAISED)
        self.update_status()
        release = self.actions[action][5]
        if release is not None:
            release()

    def on_key_press(self, event):
        action = self.key_to_action.get(event.keysym.lower())
        if action is None:
            return
        # A press right after a release means auto-repeat: the key is still held
        pending = self.pending_releases.pop(action, None)
        if pending is not None:
            self.root.after_cancel(pending)
        self.on_press(action)

    def on_key_release(self, event):
        action = self.key_to_action.get(event.keysym.lower())
        if action is None or action in self.pending_releases:
            return
        self.pending_releases[action] = self.root.after(
            KEY_RELEASE_DEBOUNCE_MS, lambda: self.finish_key_release(action)
        )

    def finish_key_release(self, action):
        self.pending_releases.pop(action, None)
        self.on_release(action)

    def release_all(self, event=None):
        for pending in self.pending_releases.values():
            self.root.after_cancel(pending)
        self.pending_releases.clear()
        for action in list(self.active):
            self.on_release(action)

    def update_status(self):
        self.status.config(text=", ".join(sorted(self.active)) if self.active else "Idle")

    def on_close(self):
        self.release_all()
        # TODO: Close the drone connection (self.drone.close_connection)
        self.root.destroy()

    # ------------------------------------------------------------------
    # Takeoff and land. The movements are methods of Drone
    # ------------------------------------------------------------------
    def takeoff(self):
        # Runs in a thread because it blocks until the target altitude is reached
        threading.Thread(target=self.run_takeoff, args=(2,), daemon=True).start()

    def run_takeoff(self, height):
        # TODO (V-09): Use self.drone. This opens a second connection on the same UDP port, which receives all the
        # messages from then on. Land still works, but it prints a false "No ACK" and freezes the window for 3 s.
        # It cannot work over the serial port of the Raspberry
        drone = Drone(self.drone.connection_string)
        drone.wait_for_heartbeat()
        drone.takeoff_wrapper(height)

    def land(self):
        # TODO: Choose between RTL and LAND. The button says Land, but RTL flies back to the launch point first
        self.drone.change_mode('RTL')


if __name__ == "__main__":
    drone = Drone()
    drone.wait_for_heartbeat()

    root = tk.Tk()
    app = ManualControl(root, drone)
    root.mainloop()
