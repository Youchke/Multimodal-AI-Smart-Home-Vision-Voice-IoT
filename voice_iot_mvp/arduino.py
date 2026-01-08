import os
import serial
import time

# Simulation avoids crashing when no Arduino is connected.
simulation_mode = os.getenv("SIMULATION", "false").lower() == "true"
port = os.getenv("ARDUINO_PORT", "COM3")
baudrate = 9600
_ser = None


def init_serial():
    """Initialize serial connection if not in simulation."""
    global _ser, simulation_mode
    if simulation_mode:
        print("Mode simulation active (Arduino non connecte)")
        return
    try:
        _ser = serial.Serial(port, baudrate, timeout=1)
        time.sleep(2)
        print(f"Arduino connecte sur {port}")
    except Exception as exc:
        print(f"Arduino indisponible, bascule en simulation ({exc})")
        simulation_mode = True


def send_command(command: str):
    if simulation_mode:
        print(f"[SIMULATION] Commande envoyee : {command}")
        return
    if _ser is None:
        raise RuntimeError("Port serie non initialise")
    _ser.write(f"{command}\n".encode())
