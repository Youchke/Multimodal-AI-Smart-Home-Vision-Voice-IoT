# 🤖 Assistant Domotique Multimodal (Vision + Voix + IoT)

Ce projet est un système complet de "Maison Intelligente" capable de comprendre des commandes provenant à la fois de la **Vision par Ordinateur** (Langue des Signes) et de la **Reconnaissance Vocale**. Une IA centrale (LangGraph) orchestre ces entrées pour piloter du matériel réel ou simulé (Arduino).

---

## 🌟 Caractéristiques principales

- **Vision (SLR)** : Reconnaissance en temps réel de l'alphabet (SIB-I) via MediaPipe et un modèle CNN personnalisé.
- **Voix (STT + Biométrie)** : Traitement asynchrone des commandes vocales avec **vérification de l'identité du locuteur** (Speaker Verification).
- **Interface Web** : Dashboard interactif en temps réel (FastAPI + Socket.io) pour le monitoring et le contrôle manuel.
- **Cerveau IA** : Orchestration intelligente via LangGraph (OpenAI/GPT) capable de décider d'actions complexes.
- **Contrôle IoT** : Pilotage de LED, Servomoteur (porte) et Capteurs de température via Arduino.
- **Mode Multimodal** : Vision, Audio et Interface Web fonctionnent en simultané sans blocage.

---

## 🏗️ Architecture du Système

```mermaid
graph TD
    subgraph "Entrées (Inputs)"
        Cam[Caméra]
        Mic[Microphone]
        Dash_In[Interface Web : Boutons]
    end

    subgraph "Traitement (Logic)"
        V_Eng[VisionEngine : SLR]
        V_Thread[VoiceThread : Listening + Verification]
        LG[Agent LangGraph : Decision]
        D_Srv[Dashboard Server : FastAPI]
    end

    subgraph "Sorties (Outputs)"
        Ard[Arduino : Matériel]
        TTS[Synthèse Vocale]
        Dash_Out[Dashboard Web : Feedback]
    end

    Cam --> V_Eng --> LG
    Mic --> V_Thread --> LG
    Dash_In --> D_Srv --> LG
    LG --> Ard
    LG --> TTS
    LG --> D_Srv
    V_Eng --> D_Srv
    V_Thread --> D_Srv
    D_Srv --> Dash_Out
```

---

## 🚀 Guide d'installation de A à Z

### 1. Pré-requis
- Python 3.9+
- Une Webcam et un Microphone actifs.
- Une clé API OpenRouter (ou OpenAI).

### 2. Installation
Ouvrez un terminal à la racine du projet :

```bash
# Créer l'environnement virtuel
python -m venv venv

# Activer l'environnement (Windows)
.\venv\Scripts\activate

# Installer toutes les dépendances
pip install -r requirements.txt
```

### 3. Configuration
Créez un fichier `.env` à la racine (ou utilisez celui existant) :
```env
OPENROUTER_API_KEY=votre_cle_ici
OPENROUTER_MODEL="openai/gpt-3.5-turbo"
SIMULATION=true  # Mettre à false si vous branchez l'Arduino
ARDUINO_PORT=COM3
```

---

## 🕹️ Comment utiliser le projet

Lancez le script principal :
```bash
python main_multimodal.py
```

### Commandes par Signes (Caméra)
Placez votre main face à la caméra et maintenez le signe pendant **1 seconde** :
- **A** : Allumer la lumière.
- **E** : Éteindre la lumière.
- **O** : Ouvrir la porte.
- **C** : Fermer la porte.
- **T** : Demander la température.

### Commandes Vocales & Sécurité
Parlez simplement à votre micro (ex: *"Peux-tu ouvrir la porte ?"*). 
> [!IMPORTANT]
> Le système inclut une **vérification du locuteur**. Si votre voix n'est pas reconnue/autorisée, l'accès sera refusé.

![Accès refusé](docs/porte_refuse.png)

---

## 🖥️ Interface de Contrôle (Dashboard)

Une interface web moderne est disponible pour monitorer le système en temps réel.
- **URL** : `http://localhost:8000/dashboard`
- **Fonctionnalités** : Flux vidéo en direct, logs d'activité, état des capteurs et contrôle manuel des équipements.

![Dashboard Interface](docs/interface_temperature.png)

---

## 📁 Structure du Projet
- `main_multimodal.py` : Point d'entrée principal (concurrence threads).
- `vision_engine.py` : Logique de reconnaissance de signes optimisée.
- `speech_manager.py` : Gestionnaire de file d'attente pour la voix (évite les conflits).
- `voice_iot_mvp/` : Dossier contenant l'agent LangGraph et la communication Arduino.
- `Sign Language Recognition/` : Contient les modèles CNN et les poids `.pth`.

---

## 🛠️ Dépannage
- **Erreur Import** : Assurez-vous d'avoir bien installé les `requirements.txt`.
- **Caméra non visible** : Fermez toute autre application utilisant la webcam.
- **Microphone** : Le système utilise `speech_recognition`, assurez-vous d'avoir une connexion internet pour la transcription Google STT.

---
*Projet développé pour une intégration IA & Robotique complète.*
