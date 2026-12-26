import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # drone.py is one folder up

from drone import Drone

if __name__ == "__main__":

    drone = Drone()

    drone.wait_for_heartbeat()

    drone.change_mode('GUIDED')

    drone.arm_motors()

    drone.takeoff(40)

    while True:
        drone.send_distance(200)
        time.sleep(0.2)
