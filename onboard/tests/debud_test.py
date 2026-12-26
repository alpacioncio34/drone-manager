import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # drone.py is one folder up

from drone import Drone

HEIGHT = 40

def main():
    drone = Drone()
    drone.wait_for_heartbeat()
    drone.takeoff_wrapper(height=HEIGHT)

if __name__ == "__main__":
    main()
