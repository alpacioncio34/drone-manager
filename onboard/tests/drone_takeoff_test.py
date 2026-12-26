import sys
from pathlib import Path
from time import sleep

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # drone.py is one folder up

from drone import Drone

if __name__ == "__main__":
    # Connect to the drone
    drone = Drone()

    # Wait for the drone's heartbeat
    drone.wait_for_heartbeat()

    # Change flight mode to GUIDED
    drone.change_mode("GUIDED")

    # Arm the motors
    drone.arm_motors()

    # Take off to a height of 50 meters
    drone.takeoff(50)

    sleep(5)  # Wait for a few seconds to ensure the drone has taken off

    # TODO: Check the coordinates, this point is in the middle of the South Atlantic. Perhaps the latitude is 42.2027
    #drone.go_to_local(10, 20, -10)  # Example coordinates and altitude
    drone.go_to(-42.2027, 3.4159)

    #drone.set_speed(10)  # Set speed to 10 m/s
    #drone.follow_gps()  # Follow the path defined in gps_data.txt
