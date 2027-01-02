"""Drone: controls one ArduCopter over MAVLink.

    drone = Drone()                  # SITL, udp:127.0.0.1:14550
    drone.wait_for_heartbeat()       # always before the first command
    drone.takeoff_wrapper(10)        # GUIDED + arm + take off to 10 m
    drone.go_to(36.5085, -6.2813)
    drone.land()
    drone.close_connection()

For several drones, create one instance per connection:

    first = Drone('udp:127.0.0.1:14550')
    second = Drone('udp:127.0.0.1:14560')
"""
from pymavlink import mavutil
import time

DEFAULT_CONNECTION = 'udp:127.0.0.1:14550'

VEL_ONLY          = 0x0DC7  # ignore pos, accel, yaw, yaw_rate
VEL_AND_YAW_RATE  = 0x05C7  # ignore pos, accel, yaw; use yaw_rate

# Speeds of the manual control
# DONE: ADR-012 sets 1 m/s, and 0.5 m/s to go up and down
# DONE: 5 rad/s is 286 degrees per second, check if it was meant to be degrees
MANUAL_SPEED = 1     # m/s
MANUAL_YAW_RATE = 5  # rad/s


class Drone:
    # TODO (V-09): Use a single reader. If two threads wait for messages on the same Drone, they steal them from each other
    # TODO: Ask ArduPilot for the messages we need (SET_MESSAGE_INTERVAL). Now it is MAVProxy who asks for them,
    # without it GLOBAL_POSITION_INT does not arrive and takeoff and land wait forever
    def __init__(self, connection_string=DEFAULT_CONNECTION):
        self.connection_string = connection_string
        self.master = mavutil.mavlink_connection(connection_string)

    # ------------------------------------------------------------------
    # Connection and messages
    # ------------------------------------------------------------------
    def wait_for_heartbeat(self):
        """Confirms the connection. No command can be sent before the first heartbeat."""
        # TODO: Add a timeout, it waits forever if there is no drone
        print("Waiting for dron heartbeat..")
        self.master.wait_heartbeat()
        print("¡Connection established!")

    def wait_for_ack(self, command, timeout=3):
        """Waits until the drone answers a command. Returns True only if the command was accepted.

        In order to obtain a better security, we wait for the ACK of some commands: it confirms that the drone
        has received the command and is executing it.
        """
        # TODO: Weakness: Dron might have been armed but ACK got lost.
        while True:
            # We listen only for ACK messages, and we check if the command is the one we are waiting for
            ack_msg = self.master.recv_match(type='COMMAND_ACK', blocking=True, timeout=timeout)

            if ack_msg is None:
                print(f"No ACK received for command {command} within {timeout} seconds.")
                return False

            if ack_msg.command == command:
                if ack_msg.result == mavutil.mavlink.MAV_RESULT_ACCEPTED:
                    print(f"ACK received for command {command}: ACCEPTED")
                    return True
                else:
                    print(f"ACK received for command {command}: REJECTED with result {ack_msg.result}")
                    return False

    def print_telemetry_seconds(self, duration):
        """Prints all the telemetry messages received from the drone during X seconds."""
        start_time = time.time()
        while time.time() - start_time < duration:
            msg = self.master.recv_match(blocking=True)
            if msg is not None:
                print(msg)

    def print_telemetry(self):
        """Prints all the telemetry messages received from the drone. It never ends."""
        while True:
            # blocking=True means that the function will wait until a message is received before continuing
            msg = self.master.recv_match(blocking=True)
            if msg is not None:
                print(msg)

    def close_connection(self):
        print("Closing connection...")
        self.master.close()

    # ------------------------------------------------------------------
    # Modes, arming, takeoff and landing
    # ------------------------------------------------------------------
    def _send_mode(self, mode_name):
        mode_id = self.master.mode_mapping()[mode_name]
        self.master.mav.command_long_send(
            self.master.target_system,
            self.master.target_component,
            mavutil.mavlink.MAV_CMD_DO_SET_MODE,
            0,
            mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
            mode_id,
            0, 0, 0, 0, 0
        )

    def change_mode(self, mode_name):
        """Changes the flight mode ("GUIDED", "LAND", "RTL"...). Returns True if the drone accepts it."""
        self._send_mode(mode_name)
        print("Mode changed to", mode_name)
        return self.wait_for_ack(mavutil.mavlink.MAV_CMD_DO_SET_MODE)

    def stop_command(self):
        """Switches to LOITER. Returns True if the drone accepts it. To only stop a movement, use stop_moving."""
        # DONE (V-03): Without a radio, LOITER reads the throttle at zero and the drone descends:Using Break
        self._send_mode("BRAKE")
        return self.wait_for_ack(mavutil.mavlink.MAV_CMD_DO_SET_MODE)

    def arm_motors(self, timeout=5):
        """Arms the motors and blocks until they are armed.
            After refactor: This returns a boolean and you decide what to do when you use it
        """
        print("Armando motores...")
        self.master.mav.command_long_send(
            self.master.target_system,
            self.master.target_component,
            mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
            0,  # Confirmation
            1,  # 1 arm, 0 disarm
            0, 0, 0, 0, 0, 0
        )
        # Wait for confirmation
        if not self.wait_for_ack(mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM):
            print("Arming not confirmed.")
            return False

        # The ACK accepts the command; the heartbeat confirms the real state
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.master.wait_heartbeat(timeout=1)
            if self.master.motors_armed():
                print("¡Motors armed!")
                return True

        print("Motors not armed in time.")
        return False

    def takeoff(self, height):
        """Takes off and blocks until the drone reaches the height (meters). It must be armed and in GUIDED."""
        # TODO: Change to LOITER or BRAKE if fails
        # TODO: Arm by itself if it is rejected because the motors are not armed (docs/pendientes.md, list A)
        # TODO: Add a timeout and a margin (95 % of the height), it waits forever if the drone does not get there
        # TODO: Return True at the end. Now it returns None, so "if drone.takeoff(10):" is never true
        print(f"Taking off to {height} meters...")
        self.master.mav.command_long_send(
            self.master.target_system,
            self.master.target_component,
            mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
            0, 0, 0, 0, 0, 0, 0,
            height
        )
        if not self.wait_for_ack(mavutil.mavlink.MAV_CMD_NAV_TAKEOFF):
            print("Takeoff rejected.")
            return False
        # Wait for the drone to reach the desired altitude
        reached = False
        while not reached:
            msg = self.master.recv_match(type='GLOBAL_POSITION_INT', blocking=True)
            if msg is not None:
                current_altitude = msg.relative_alt / 1000.0  # Convert to meters
                print(f"Current altitude: {current_altitude:.2f} m")
                if current_altitude >= height:
                    reached = True
                    print("Target altitude reached!")

    def takeoff_wrapper(self, height):
        """Whole takeoff: GUIDED, arm the motors and take off. Blocks until the drone reaches the height (meters)."""
        if not self.change_mode("GUIDED"):
            return False
        if not self.arm_motors():
            return False
        return self.takeoff(height)

    def land(self):
        """Switches to LAND and blocks until the drone is on the ground."""
        # TODO: Wait until it disarms, or use a margin. It only ends if a message says exactly 0 mm (in SITL it did end)
        self.change_mode("LAND")
        # Wait for the drone to land
        reached = False
        while not reached:
            msg = self.master.recv_match(type='GLOBAL_POSITION_INT', blocking=True)
            if msg is not None:
                current_altitude = msg.relative_alt / 1000.0  # Convert to meters
                print(f"Current altitude: {current_altitude:.2f} m")
                if current_altitude == 0:
                    reached = True
                    print("Target altitude reached!")

    # ------------------------------------------------------------------
    # Position and speed. These only send the message: they do not wait for the drone to get there
    # ------------------------------------------------------------------
    def go_to_local(self, x, y, z):
        """Goes to a point in meters from the origin: x north, y east, z down.

        z = 0 is the ground level, so if we want to go up, we need to set a negative value for z.
        For example, to be at 10 meters of height, z = -10.
        """
        self.master.mav.send(mavutil.mavlink.MAVLink_set_position_target_local_ned_message(
            10,  # time_boot_ms (not used)
            self.master.target_system,
            self.master.target_component,
            mavutil.mavlink.MAV_FRAME_LOCAL_NED,  # Coordinate frame
            0b0000111111111000,  # Type mask: ignore velocity and acceleration
            x,  # X position (North)
            y,  # Y position (East)
            z,  # Z position (Down)
            0,  # X velocity (not used)
            0,  # Y velocity (not used)
            0,  # Z velocity (not used)
            0,  # X acceleration (not used)
            0,  # Y acceleration (not used)
            0,  # Z acceleration (not used)
            0,  # Yaw (not used)
            0   # Yaw rate (not used)
        ))

    def go_to(self, lat, lon, altitude):
        """Goes to a GPS point. The altitude is in meters above the launch point."""
        # TODO: Use MAV_CMD_DO_REPOSITION, which does have an ACK (docs/acciones-y-protocolo.md)
        # TODO: Make the altitude mandatory. Without it, a drone flying at 50 m comes down to 10 m
        # Scaling the latitude and longitude to the required format (degrees * 1e7)
        lat = int(lat * 1e7)
        lon = int(lon * 1e7)
        self.master.mav.send(mavutil.mavlink.MAVLink_set_position_target_global_int_message(
            10,  # time_boot_ms (not used)
            self.master.target_system,
            self.master.target_component,
            mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT,  # Coordinate frame
            0b0000111111111000,  # Type mask: ignore velocity and acceleration
            lat,  # Latitude (scaled)
            lon,  # Longitude (scaled)
            altitude,  # Altitude (meters)
            0,  # X velocity (not used)
            0,  # Y velocity (not used)
            0,  # Z velocity (not used)
            0,  # X acceleration (not used)
            0,  # Y acceleration (not used)
            0,  # Z acceleration (not used)
            0,  # Yaw (not used)
            0   # Yaw rate (not used)
        ))

    def follow_gps(self):
        '''
        This function consists of 2 parts, the first one reads the data from the source
        (in this case, the walk_sim.py script) and the second one sends the data to the drone, using go_to.
        It never ends.
        '''
        # TODO: Add a pause, it sends the same point thousands of times per second (ADR-009 sets 5 Hz at most)
        # TODO: gps_data.txt is searched in the current folder, so walk_sim.py has to run from the same one
        while True:
            # Read GPS data from the source
            with open("gps_data.txt", "r") as file:
                gps_data = file.read().strip()
                if gps_data:
                    lat, lon = map(float, gps_data.split(","))
                    print(f"Received GPS data -> Latitude: {lat:.6f} | Longitude: {lon:.6f}")
                    # Send the GPS data to the drone
                    self.go_to(lat, lon,10) # ALTITUDE FIXED, TODO: Read and use actual drone altitude

    def set_speed(self, speed):
        """Sets the ground speed (m/s) used to go to a point."""
        # TODO: Check the ACK, now a rejection goes unnoticed
        self.master.mav.command_long_send(
            self.master.target_system,
            self.master.target_component,
            mavutil.mavlink.MAV_CMD_DO_CHANGE_SPEED,
            0,  # Confirmation
            1,  # Speed type (0 = airspeed, 1 = groundspeed)
            speed,  # Speed value
            -1,  # Throttle (not used)
            0, 0, 0, 0
        )

    def set_speed_local_origin(self, vx, vy, vz):
        """Moves at a speed (m/s) based on the local origin: vx north, vy east, vz down."""
        self.master.mav.set_position_target_local_ned_send(
            0,                                    # time_boot_ms (int)
            self.master.target_system,            # target_system (int)
            self.master.target_component,         # target_component (int)
            mavutil.mavlink.MAV_FRAME_LOCAL_NED,  # coordinate_frame (int)
            0b0000111111000111,                   # type_mask (only the speeds are active)
            0, 0, 0,                              # x, y, z (float)
            vx, vy, vz,                           # vx, vy, vz (float)
            0, 0, 0,                              # afx, afy, afz (float)
            0, 0                                  # yaw, yaw_rate (float)
        )

    def set_speed_local(self, vx, vy, vz, yaw_rate=0.0,
                        frame=mavutil.mavlink.MAV_FRAME_BODY_OFFSET_NED):
        """Moves at a speed (m/s) based on the drone: vx forward, vy right, vz down. yaw_rate is in rad/s."""
        self.master.mav.set_position_target_local_ned_send(
            0,                                   # time_boot_ms (ignored)
            self.master.target_system, self.master.target_component,
            frame,
            VEL_AND_YAW_RATE,
            0, 0, 0,                             # position (ignored)
            vx, vy, vz,                          # m/s
            0, 0, 0,                             # accel (ignored)
            0, yaw_rate)                         # yaw ignored, yaw_rate rad/s

    # ------------------------------------------------------------------
    # Manual control: call a movement when the control is pressed and stop_moving when it is released.
    # The drone must be flying in GUIDED
    # ------------------------------------------------------------------
    # TODO: Repeat the speed at 5 Hz while the control is pressed (ADR-012). Now it is sent only once and ArduPilot
    # stops the drone after 3 s (GUID_TIMEOUT), even if the control is still pressed
    # TODO: Add up the pressed controls (ADR-012). Now the last one replaces the others, and releasing one stops them all
    def move_forward(self):
        self.set_speed_local(MANUAL_SPEED, 0, 0)

    def move_backward(self):
        self.set_speed_local(-MANUAL_SPEED, 0, 0)

    def move_left(self):
        self.set_speed_local(0, -MANUAL_SPEED, 0)

    def move_right(self):
        self.set_speed_local(0, MANUAL_SPEED, 0)

    def move_up(self):
        self.set_speed_local(0, 0, -MANUAL_SPEED)

    def move_down(self):
        self.set_speed_local(0, 0, MANUAL_SPEED)

    def yaw_left(self):
        self.set_speed_local(0, 0, 0, -MANUAL_YAW_RATE)

    def yaw_right(self):
        self.set_speed_local(0, 0, 0, MANUAL_YAW_RATE)

    def stop_moving(self):
        self.set_speed_local(0, 0, 0)

    # ------------------------------------------------------------------
    # Sensors
    # ------------------------------------------------------------------
    def send_distance(self, distance_cm, orientation=0):
        """Sends the reading of a distance sensor, real or simulated, to ArduPilot."""
        self.master.mav.distance_sensor_send(
            int(time.time() * 1000) & 0xFFFFFFFF,  # time_boot_ms
            20,             # min_distance (cm): the minimum your sensor could measure
            800,            # max_distance (cm): maximum range of the sensor
            distance_cm,    # current_distance (cm): the current reading
            0,              # type: 0 = LASER (lidar)
            0,              # sensor id (0 is fine if you only simulate one)
            orientation,    # 0 = facing forward; each +1 is 45 degrees more, clockwise
            0               # covariance, 0 = unknown/not used
        )
