'''
    The idea of the test is that the drone takes off and then follows the gps coordinates on a given file, for now, the coordinates are just written
    in a gps_data.txt file, in order for this to work on real life, data parsing would be needed, or perhaps a change of format.
'''
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # drone.py is one folder up

from drone import Drone

WALK_SCRIPT = Path(__file__).with_name("walk_sim.py")

HEIGHT = 40

# Taking off
if __name__ == "__main__":
    drone = Drone()

    drone.wait_for_heartbeat()

    drone.change_mode("GUIDED")

    drone.arm_motors()

    drone.takeoff(HEIGHT)

    # Launching the walking simulator subprocess
    takeoff_proc = subprocess.Popen([sys.executable, str(WALK_SCRIPT)])

    time.sleep(5)

    drone.follow_gps()
