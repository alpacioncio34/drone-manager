import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # drone.py is one folder up

from drone import Drone

if __name__ == "__main__":
    drone = Drone()
    # TODO: The text says DISTANCE_SENSOR, but the messages below are GLOBAL_POSITION_INT
    print("Listening for DISTANCE_SENSOR...")

    while True:
        msg = drone.master.recv_match(type='GLOBAL_POSITION_INT', blocking=True, timeout=5)
        if msg is None:
            print("No message was recieved")
            continue
        print(msg)
