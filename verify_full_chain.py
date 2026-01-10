import requests
import time
import os

# Configuration forcée pour le test (correspond à votre .env idéal)
WOKWI_URL = "http://localhost:8180"

print("=== DIAGNOSTIC FINAL : PYTHON <-> WOKWI (PORT 8180) ===")
print("Objectif : Vérifier que la LED, la Porte et l'OLED réagissent.")

def test_action(endpoint, name):
    try:
        print(f"\n[{name}] Envoi commande...")
        res = requests.get(f"{WOKWI_URL}{endpoint}", timeout=2)
        if res.status_code == 200:
            print(f"✅ SUCCÈS : {name} ACTIVÉ (Réponse ESP32: {res.text})")
            return True
        else:
            print(f"❌ ERREUR HTTP : {res.status_code}")
            return False
    except Exception as e:
        print(f"❌ ERREUR CONNEXION : {e}")
        print(">> Assurez-vous que la simulation Wokwi tourne dans le dossier 'esp32-http-server-main'")
        return False

# 1. Test LED
test_action("/led/on", "LUMIÈRE ON")
time.sleep(1)
test_action("/led/off", "LUMIÈRE OFF")

# 2. Test PORTE (Servo)
time.sleep(1)
test_action("/door/open", "OUVRIR PORTE")
time.sleep(1)
test_action("/door/close", "FERMER PORTE")

# 3. Test TEMPÉRATURE (OLED)
time.sleep(1)
print(f"\n[TEMPÉRATURE] Lecture capteur + Affichage OLED...")
try:
    res = requests.get(f"{WOKWI_URL}/temp", timeout=2)
    if res.status_code == 200:
        print(f"✅ SUCCÈS : Température reçue = {res.text}°C")
        print("👀 VÉRIFICATION VISUELLE :")
        print("   Regardez l'écran OLED simulé.")
        print(f"   Il doit afficher : 'Temp: {res.text}C'")
    else:
        print(f"❌ ERREUR HTTP : {res.status_code}")
except Exception as e:
    print(f"❌ ERREUR CONNEXION : {e}")

print("\n=== FIN DU DIAGNOSTIC ===")
print("Si tous les ✅ sont là, lancez 'python main_multimodal.py' !")
