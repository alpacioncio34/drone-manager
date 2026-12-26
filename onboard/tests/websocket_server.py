"""Servidor WebSocket: cada boton del ESP32 lanza una funcion de Python.

pip install websockets
python onboard/tests/websocket_server.py
"""
import asyncio
import csv
import sys
import time
from pathlib import Path

import websockets

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # drone.py is one folder up

from drone import Drone

HOST, PORT = "0.0.0.0", 8765

drone = Drone()

drone.wait_for_heartbeat()


def yaw_right_press():
    print("yaw_right pressed")
    drone.yaw_right()


def yaw_right_release():
    print("yaw_right released")
    drone.stop_moving()


# Drone's actions are the same as in manual control (see: manual_control.py)
ACTIONS = {
    1: (drone.move_up, drone.stop_moving),
    2: (drone.move_down, drone.stop_moving),
    3: (drone.move_left, drone.stop_moving),
    4: (drone.move_forward, drone.stop_moving),
    5: (drone.move_backward, drone.stop_moving),
    6: (drone.move_right, drone.stop_moving),
    7: (drone.yaw_left, drone.stop_moving),
    8: (yaw_right_press, yaw_right_release),
}

log_file = open("latencias.csv", "a", newline="")
log = csv.writer(log_file)


# TODO: Call drone.stop_moving() if the ESP32 disconnects with a button pressed. Now nobody stops the drone until
# GUID_TIMEOUT (3 s), and once the speed is repeated at 5 Hz (ADR-012) it would never stop
async def handler(ws):
    print("ESP32 conectado:", ws.remote_address)
    loop = asyncio.get_running_loop()
    async for msg in ws:
        t_rx = time.perf_counter()
        # Formatos:  "B,<id>,<seq>,<1=pulsa|0=suelta>"
        #            "L,<seq>,<rtt_us>" latencia medida por el ESP32
        parts = msg.split(",")
        if parts[0] == "B":
            btn, seq, pressed = int(parts[1]), int(parts[2]), int(parts[3])
            await ws.send(f"A,{seq}")  # ack inmediato (el ESP32 mide el RTT)
            on_press, on_release = ACTIONS.get(btn, (None, None))
            fn = on_press if pressed else on_release
            if fn:
                await loop.run_in_executor(None, fn)
        elif parts[0] == "L":
            seq, rtt_us = int(parts[1]), int(parts[2])
            log.writerow([time.time(), seq, rtt_us])
            log_file.flush()
            print(f"seq {seq}: RTT {rtt_us / 1000:.1f} ms")


async def main():
    async with websockets.serve(handler, HOST, PORT, ping_interval=None):
        print(f"Escuchando en ws://{HOST}:{PORT}")
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
