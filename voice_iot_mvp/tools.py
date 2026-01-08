from arduino import send_command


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
    send_command("GET_TEMP")
    return "J'affiche la temperature sur l'ecran."


def chat_response(text: str):
    return text
