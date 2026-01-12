from arduino import send_command
import json
import sys
import os

# Allow import of dashboard_manager from root
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from dashboard_manager import dashboard_manager

def led_on():
    send_command("LED_ON")
    dashboard_manager.update_state("led", "ON")
    dashboard_manager.add_log("IoT", "Lampe allumée")
    return "La lampe est allumee."

def led_off():
    send_command("LED_OFF")
    dashboard_manager.update_state("led", "OFF")
    dashboard_manager.add_log("IoT", "Lampe éteinte")
    return "La lampe est eteinte."

def door_open():
    send_command("DOOR_OPEN")
    dashboard_manager.update_state("door", "OPEN")
    dashboard_manager.add_log("IoT", "Porte ouverte")
    return "La porte est ouverte."

def door_close():
    send_command("DOOR_CLOSE")
    dashboard_manager.update_state("door", "CLOSED")
    dashboard_manager.add_log("IoT", "Porte fermée")
    return "La porte est fermee."

def show_temperature():
    result = send_command("GET_TEMP")
    if result:
        try:
            clean_res = result.strip()
            temp_val = "inconnue"
            if "{" in clean_res:
                data = json.loads(clean_res)
                temp_val = data.get("temperature", "inconnue")
            else:
                temp_val = clean_res
            
            dashboard_manager.update_state("temperature", temp_val)
            return f"La temperature actuelle est de {temp_val} degres Celsius."
        except:
             return f"La temperature est : {result}"
    return "Je n'ai pas pu recuperer la temperature du simulateur."

def chat_response(text: str):
    return text
