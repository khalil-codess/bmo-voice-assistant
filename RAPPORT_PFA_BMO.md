# Rapport de Projet de Fin d'Annee

## Assistant Vocal Intelligent BMO

**Realise par :** [Votre nom]  
**Encadre par :** [Nom de l'encadrant]  
**Etablissement :** [Nom de l'etablissement]  
**Annee universitaire :** 2025 - 2026

---

## Remerciements

Je tiens a remercier mon encadrant pour son accompagnement, ses conseils et ses remarques tout au long de la realisation de ce projet. Je remercie egalement toutes les personnes qui m'ont aide, directement ou indirectement, a ameliorer la conception, le developpement et les tests de cet assistant vocal.

---

## Resume

Ce projet consiste a concevoir et developper un assistant vocal intelligent nomme **BMO**, capable de comprendre des commandes vocales et textuelles, de repondre naturellement a l'utilisateur et d'executer plusieurs actions utiles au quotidien.

L'assistant permet notamment de discuter avec un modele de langage, verifier et envoyer des emails, consulter la meteo, gerer un calendrier local, creer des rappels et fonctionner avec un Raspberry Pi 4 equipe d'un microphone USB et d'un haut-parleur.

Le backend est developpe avec **FastAPI**. La reconnaissance vocale utilise **Whisper**, la synthese vocale utilise **Edge TTS**, et les reponses intelligentes sont generees via l'API **Groq**. Le systeme integre egalement Gmail, OpenWeatherMap et un stockage local JSON pour les rappels et evenements.

**Mots-cles :** Assistant vocal, Intelligence Artificielle, Raspberry Pi, FastAPI, Whisper, Edge TTS, Groq, Gmail, OpenWeatherMap.

---

## Abstract

This project presents the design and implementation of an intelligent voice assistant named **BMO**. The assistant supports text and voice interaction, natural conversation, email management, weather requests, local calendar events, reminders, and Raspberry Pi deployment.

The backend is built using **FastAPI**. Speech-to-text is handled by **Whisper**, text-to-speech by **Edge TTS**, and the conversational intelligence by **Groq API**. The system also integrates Gmail, OpenWeatherMap, local JSON storage, and a Raspberry Pi voice client.

**Keywords:** Voice Assistant, Artificial Intelligence, Raspberry Pi, FastAPI, Whisper, Edge TTS, Groq, Gmail, OpenWeatherMap.

---

## Table des Matieres

1. Introduction generale  
2. Problematique  
3. Objectifs du projet  
4. Etude de l'existant  
5. Specification des besoins  
6. Architecture generale  
7. Technologies utilisees  
8. Conception du systeme  
9. Realisation  
10. Tests et evaluation  
11. Deploiement sur Raspberry Pi 4  
12. Limites et perspectives  
13. Conclusion generale  
14. Bibliographie  

---

# 1. Introduction Generale

Les assistants vocaux sont devenus des outils importants dans la vie quotidienne. Ils permettent aux utilisateurs d'interagir avec des systemes informatiques en utilisant la voix, ce qui rend l'acces aux services numeriques plus naturel et plus rapide.

Ce projet vise a developper un assistant vocal intelligent appele **BMO**, capable de fonctionner sur ordinateur et sur **Raspberry Pi 4**. L'assistant peut comprendre des commandes, repondre oralement, executer des actions comme l'envoi d'emails, la consultation de la meteo, la creation de rappels et la gestion d'evenements.

Le projet combine plusieurs domaines : developpement backend, intelligence artificielle, traitement automatique de la parole, integration d'APIs externes et deploiement embarque.

---

# 2. Problematique

Les assistants vocaux existants comme Alexa, Google Assistant ou Siri sont puissants, mais ils dependent souvent d'ecosystemes fermes. Ils sont difficiles a personnaliser et ne donnent pas toujours un controle complet sur les donnees ou les fonctionnalites.

La problematique principale de ce projet est donc :

> Comment concevoir un assistant vocal personnalisable, extensible et deployable sur Raspberry Pi, capable d'executer des taches utiles telles que la gestion des emails, du calendrier, de la meteo et des rappels ?

---

# 3. Objectifs du Projet

Les objectifs principaux du projet sont :

- Creer un assistant vocal intelligent nomme BMO.
- Permettre une interaction en texte et en voix.
- Integrer un modele de langage pour les conversations naturelles.
- Ajouter une reconnaissance vocale avec Whisper.
- Ajouter une synthese vocale avec Edge TTS.
- Permettre la verification et l'envoi d'emails via Gmail.
- Permettre la consultation de la meteo via OpenWeatherMap.
- Ajouter un calendrier local avec creation d'evenements.
- Ajouter des rappels et alarmes locaux.
- Ajouter un mode Raspberry Pi avec microphone USB et haut-parleur.
- Ajouter un mode mot-cle de reveil : "Hey BMO".
- Supporter les commandes en anglais et en francais.

---

# 4. Etude de l'Existant

## 4.1 Assistants vocaux populaires

Les assistants vocaux commerciaux offrent plusieurs fonctionnalites : controle domotique, recherche web, meteo, rappels, musique et messagerie. Cependant, ils sont souvent limites par leurs plateformes.

## 4.2 Limites des solutions existantes

- Personnalisation limitee.
- Dependances fortes aux services cloud.
- Difficulte d'ajouter des fonctionnalites specifiques.
- Peu de controle sur l'architecture interne.
- Integration locale parfois complexe.

## 4.3 Positionnement de BMO

BMO est concu comme un assistant vocal modulaire. Son architecture separe clairement le backend, les services IA, les outils et le client Raspberry Pi. Cette separation facilite l'ajout de nouvelles fonctionnalites.

---

# 5. Specification des Besoins

## 5.1 Besoins fonctionnels

Le systeme doit permettre :

- La conversation textuelle avec l'utilisateur.
- La conversation vocale avec un microphone.
- La transcription de la voix en texte.
- La transformation des reponses texte en audio.
- La verification des emails non lus.
- L'envoi d'emails.
- La consultation de la meteo.
- La creation d'evenements dans un calendrier local.
- La consultation des evenements du jour.
- La creation de rappels et alarmes.
- L'activation par mot-cle vocal "Hey BMO".
- L'utilisation en anglais et en francais.

## 5.2 Besoins non fonctionnels

- Le systeme doit etre modulaire.
- Le backend doit etre simple a deployer.
- Le client Raspberry Pi doit fonctionner avec microphone USB et haut-parleur.
- Les cles API doivent etre configurees dans un fichier `.env`.
- Les rappels et evenements locaux doivent etre sauvegardes dans des fichiers JSON.
- Le systeme doit rester extensible.

---

# 6. Architecture Generale

L'architecture du projet est composee de quatre grandes parties :

- Interface utilisateur web : `index.html`
- Client vocal Raspberry Pi : `pi_voice_client.py`
- Backend FastAPI : `main.py` et les routeurs
- Services internes : LLM, STT, TTS, outils, meteo, calendrier, rappels

## 6.1 Diagramme d'architecture

Le diagramme complet est disponible dans :

[ARCHITECTURE_DIAGRAM.md](C:/Users/MSI/Desktop/bimo-backend/ARCHITECTURE_DIAGRAM.md)

## 6.2 Organisation du projet

```text
bmo-backend/
│
├── main.py
├── index.html
├── pi_voice_client.py
├── requirements.txt
├── README.md
├── .env
│
├── core/
│   ├── config.py
│   └── ws_manager.py
│
├── routers/
│   ├── chat.py
│   ├── voice.py
│   ├── email.py
│   ├── calendar.py
│   ├── reminders.py
│   └── weather.py
│
├── services/
│   ├── llm.py
│   ├── stt.py
│   ├── tts.py
│   ├── tools.py
│   ├── calendar.py
│   ├── reminders.py
│   ├── weather.py
│   └── knowledge.py
│
└── data/
    ├── calendar_events.json
    └── reminders.json
```

---

# 7. Technologies Utilisees

## 7.1 Python

Python est le langage principal du projet. Il est utilise pour le backend, les services IA, la gestion des APIs et le client Raspberry Pi.

## 7.2 FastAPI

FastAPI est utilise pour creer le backend REST et WebSocket. Il permet de definir des routes HTTP et des connexions temps reel pour le chat vocal.

## 7.3 WebSocket

Les WebSockets permettent une communication bidirectionnelle entre le client et le serveur, notamment pour le chat texte et le flux vocal.

## 7.4 Whisper

Whisper est utilise pour la reconnaissance vocale. Il transforme l'audio en texte.

Fichier concerne :

```text
services/stt.py
```

## 7.5 Edge TTS

Edge TTS est utilise pour convertir les reponses textuelles en voix.

Fichier concerne :

```text
services/tts.py
```

## 7.6 Groq API

Groq est utilise pour generer des reponses intelligentes a partir du modele de langage.

## 7.7 Gmail IMAP / SMTP

Gmail IMAP permet de lire les emails non lus. Gmail SMTP permet d'envoyer des emails.

## 7.8 OpenWeatherMap

OpenWeatherMap est utilise pour obtenir la meteo actuelle d'une ville.

## 7.9 Raspberry Pi 4

Le Raspberry Pi 4 est utilise comme plateforme embarquee pour executer le client vocal avec microphone USB et haut-parleur.

---

# 8. Conception du Systeme

## 8.1 Module Chat

Le module chat permet de recevoir les messages texte de l'utilisateur. Il utilise le service LLM pour produire une reponse ou detecter une commande.

Route principale :

```text
POST /chat/message
WS /chat/ws
```

## 8.2 Module Voice

Le module vocal recoit des donnees audio, les transcrit avec Whisper, envoie le texte au LLM, puis convertit la reponse en audio avec Edge TTS.

Route principale :

```text
WS /voice/ws
POST /voice/transcribe
```

## 8.3 Module Email

Le module email permet :

- La consultation des emails non lus.
- L'envoi d'emails.

Il utilise :

```text
Gmail IMAP
Gmail SMTP
```

## 8.4 Module Calendrier

Le calendrier permet :

- La consultation des evenements du jour.
- La creation d'evenements locaux.
- Les rappels avant les evenements.

Les donnees sont sauvegardees dans :

```text
data/calendar_events.json
```

## 8.5 Module Rappels et Alarmes

Les rappels permettent a l'utilisateur de creer une alerte avec une phrase naturelle.

Exemples :

```text
remind me in 30 seconds to drink water
rappelle-moi dans 30 secondes de boire de l'eau
```

Les donnees sont sauvegardees dans :

```text
data/reminders.json
```

## 8.6 Module Meteo

Le module meteo utilise OpenWeatherMap pour obtenir la temperature, le ressenti, la description du temps et la vitesse du vent.

Exemples :

```text
weather in Tunis
meteo a Paris
```

## 8.7 Module Wake Word

Le mode "Hey BMO" permet d'activer l'assistant vocal sans appuyer sur une touche. Le client Raspberry Pi enregistre de courts segments audio et les transcrit pour detecter la phrase :

```text
hey bmo
```

---

# 9. Realisation

## 9.1 Backend FastAPI

Le fichier `main.py` initialise l'application FastAPI et connecte tous les routeurs :

- Chat
- Voice
- Email
- Calendar
- Reminders
- Weather

## 9.2 Gestion de configuration

La configuration est centralisee dans :

```text
core/config.py
```

Les cles API et parametres sensibles sont places dans `.env`.

## 9.3 Gestion des commandes

Le fichier `services/tools.py` detecte les intentions de l'utilisateur :

- email
- envoi email
- calendrier
- rappel
- meteo
- connaissances locales

## 9.4 Support anglais et francais

BMO supporte les commandes en anglais et en francais. Par exemple :

```text
check my email
verifie mes mails
```

```text
remind me in 30 seconds to drink water
rappelle-moi dans 30 secondes de boire de l'eau
```

---

# 10. Tests et Evaluation

## 10.1 Tests fonctionnels

Les tests effectues concernent :

- La reponse du backend.
- La detection des commandes.
- La creation des rappels.
- La creation d'evenements.
- La detection anglais/francais.
- La meteo.
- L'envoi et la lecture des emails.

## 10.2 Evaluation de la precision des commandes

Un script d'evaluation a ete ajoute :

```text
scripts/evaluate_accuracy.py
```

Il teste la classification des commandes et l'extraction des informations importantes.

Resultat obtenu :

```text
BMO deterministic command accuracy: 100.0% (18/18)
```

Cette precision concerne les commandes deterministes du systeme, et non l'intelligence globale du modele LLM.

## 10.3 Exemples de tests

```powershell
Invoke-RestMethod -Uri http://localhost:8001/chat/message `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"message":"rappelle-moi dans 30 secondes de boire de l eau","session_id":"test"}'
```

```powershell
Invoke-RestMethod -Uri "http://localhost:8001/weather/today?city=Tunis"
```

---

# 11. Deploiement sur Raspberry Pi 4

## 11.1 Installation des dependances systeme

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip ffmpeg portaudio19-dev libsndfile1 mpg123
```

## 11.2 Creation de l'environnement Python

```bash
cd ~/bmo-backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 11.3 Configuration

Le fichier `.env` doit contenir :

```env
GROQ_API_KEY=your_key
WHISPER_MODEL=tiny
OPENWEATHER_API_KEY=your_key
MAIL_USERNAME=your_email@gmail.com
MAIL_PASSWORD=your_app_password
```

Sur Raspberry Pi, il est conseille d'utiliser :

```env
WHISPER_MODEL=tiny
```

## 11.4 Lancement du backend

```bash
uvicorn main:app --host 0.0.0.0 --port 8001
```

## 11.5 Lancement du client vocal

```bash
python pi_voice_client.py --url ws://127.0.0.1:8001/voice/ws
```

## 11.6 Mode Wake Word

```bash
python pi_voice_client.py \
  --url ws://127.0.0.1:8001/voice/ws \
  --transcribe-url http://127.0.0.1:8001/voice/transcribe \
  --wake-word \
  --wake-phrase "hey bmo"
```

---

# 12. Limites et Perspectives

## 12.1 Limites

- Edge TTS necessite une connexion Internet.
- Groq API necessite une connexion Internet.
- Gmail et OpenWeatherMap dependent de services externes.
- Whisper peut etre lent sur Raspberry Pi si le modele est trop grand.
- Le wake word actuel utilise Whisper, ce qui est moins optimise qu'un moteur dedie.

## 12.2 Perspectives

Les ameliorations possibles sont :

- Ajouter Piper TTS pour une synthese vocale hors ligne.
- Ajouter Vosk ou openWakeWord pour un wake word plus rapide.
- Ajouter un carnet de contacts.
- Ajouter une confirmation avant l'envoi d'email.
- Ajouter une interface d'administration.
- Ajouter une base de donnees PostgreSQL.
- Ajouter des LEDs GPIO pour afficher l'etat de BMO.
- Ajouter un demarrage automatique avec systemd sur Raspberry Pi.

---

# 13. Conclusion Generale

Ce projet a permis de concevoir un assistant vocal intelligent, modulaire et extensible. BMO peut interagir avec l'utilisateur par texte ou par voix, executer des commandes utiles et fonctionner sur Raspberry Pi 4.

Le systeme integre plusieurs technologies modernes : FastAPI, Whisper, Edge TTS, Groq, Gmail, OpenWeatherMap et WebSocket. L'architecture modulaire facilite l'ajout de nouvelles fonctionnalites.

Ce projet represente une base solide pour construire un assistant vocal personnel plus avance, capable de fonctionner dans un environnement embarque et d'assister l'utilisateur dans ses taches quotidiennes.

---

# 14. Bibliographie

- FastAPI Documentation: https://fastapi.tiangolo.com/
- OpenAI Whisper: https://github.com/openai/whisper
- Edge TTS: https://github.com/rany2/edge-tts
- Groq API Documentation: https://console.groq.com/docs
- OpenWeatherMap API: https://openweathermap.org/api
- Raspberry Pi Documentation: https://www.raspberrypi.com/documentation/
- Python Documentation: https://docs.python.org/3/
