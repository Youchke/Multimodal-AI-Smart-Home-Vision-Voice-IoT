import os
import requests
import serial
import time

# Configuration des modes
simulation_mode = os.getenv("SIMULATION", "false").lower() == "true"
wokwi_mode = os.getenv("WOKWI_MODE", "true").lower() == "true"
wokwi_ip = os.getenv("WOKWI_IP", "10.11.2.206")  # Adresse WiFi fournie par l'utilisateur

port = os.getenv("ARDUINO_PORT", "COM3")
baudrate = 9600
_ser = None

def init_serial():
    """Initialize serial connection if not in simulation or wokwi mode."""
    global _ser, simulation_mode
    if wokwi_mode:
        print(f"Mode WOKWI active : communication via http://{wokwi_ip}")
        return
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
    """Envoie une commande soit via Serial, soit via HTTP (Wokwi), soit via Console (Sim)."""
    if wokwi_mode:
        return send_wokwi_command(command)
    
    if simulation_mode:
        print(f"[SIMULATION] Commande envoyee : {command}")
        return
    
    if _ser is None:
        raise RuntimeError("Port serie non initialise")
    _ser.write(f"{command}\n".encode())

def send_wokwi_command(command: str):
    """Envoie une requête HTTP au simulateur Wokwi."""
    base_url = f"http://{wokwi_ip}"
    endpoints = {
        "LED_ON": "/led/on",
        "LED_OFF": "/led/off",
        "DOOR_OPEN": "/door/open",
        "DOOR_CLOSE": "/door/close",
        "GET_TEMP": "/temp"
    }
    
    path = endpoints.get(command)
    if not path:
        print(f"[WOKWI] Commande inconnue : {command}")
        return None
    
    try:
        url = base_url + path
        print(f"[WOKWI] Requête : {url}")
        response = requests.get(url, timeout=3)
        if response.status_code == 200:
            return response.text
        else:
            print(f"[WOKWI] Erreur HTTP {response.status_code}")
    except requests.exceptions.ConnectTimeout:
        print(f"[WOKWI] ERREUR : Délai d'attente dépassé (timeout) lors de la connexion à {wokwi_ip}.")
        print("💡 CONSEIL : Vérifiez que le 'Wokwi Bridge' est lancé et que l'adresse IP dans votre .env est correcte.")
    except Exception as e:
        print(f"[WOKWI] Erreur de connexion : {e}")
    return None
