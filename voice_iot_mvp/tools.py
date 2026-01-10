from arduino import send_command
import json

def led_on():
    send_command("LED_ON")
    return "La lampe est allumee."

def led_off():
    send_command("LED_OFF")
    return "La lampe est eteinte."

def door_open():
    send_command("DOOR_OPEN")
    return "La porte est ouverte."

def door_close():
    send_command("DOOR_CLOSE")
    return "La porte est fermee."

def show_temperature():
    result = send_command("GET_TEMP")
    if result:
        # Le simulateur renvoie souvent juste le chiffre (ex: "24.00")
        # On essaie de l'afficher directement s'il ressemble à un nombre.
        try:
            # Nettoyage basique
            clean_res = result.strip()
            # Si c'est du JSON
            if "{" in clean_res:
                data = json.loads(clean_res)
                temp = data.get("temperature", "inconnue")
                return f"La temperature actuelle est de {temp} degres Celsius."
            else:
                # Si c'est du texte brut (ex: "24.00")
                return f"La temperature actuelle est de {clean_res} degres Celsius."
        except:
             return f"La temperature est : {result}"
    return "Je n'ai pas pu recuperer la temperature du simulateur."

def chat_response(text: str):
    return text
