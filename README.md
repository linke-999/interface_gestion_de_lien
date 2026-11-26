# interface_gestion_de_lien

Site Liens

Une petite interface web + un serveur Flask pour envoyer des liens à un script, un par un, depuis n'importe quel appareil du réseau local.

On colle un lien dans la page, il entre dans une file d'attente, et un worker le passe à un script Python externe. Pendant ce temps, la page affiche l'état du serveur, la file et les 20 dernières lignes de sortie du script, en direct.

Ce dépôt ne contient que l'interface et le serveur. Le script de traitement (complet_site.py) n'est pas inclus. Voir Le script externe pour savoir ce que le serveur attend de lui, et un exemple minimal pour tester.

Fonctionnalités
Page web simple, sans framework : HTML + CSS + JavaScript pur
Un seul traitement à la fois : si plusieurs personnes envoient des liens, ils attendent leur tour (file FIFO)
Le serveur reste réactif pendant un traitement : le worker tourne dans un thread séparé
Affichage en direct :
le statut (libre / occupé)
la file d'attente et son compteur
une console avec les 20 dernières lignes de sortie du script
Plusieurs appareils voient la même file, car l'état vit côté serveur
Prévu pour tourner dans un conteneur Docker (testé sur TrueNAS Scale)
Aperçu du fonctionnement


 Navigateur (script.js)                     Serveur Flask (app.py)
┌───────────────────────┐   POST /ajouter  ┌──────────────────────────────┐
│ formulaire            │ ───────────────► │ ajoute le lien à `file`      │
│                       │                  │                              │
│ toutes les 2 s :      │   GET /etat      │ worker (thread)              │
│ statut, file, logs    │ ◄─────────────── │  └─ prend le 1er lien        │
└───────────────────────┘                  │  └─ lance complet_site.py    │
                                           │  └─ lit sa sortie → `logs`   │
                                           └──────────────────────────────┘
Structure du dépôt
.
├── app.py              # serveur Flask + file d'attente + worker
├── requirements.txt    # dépendances Python (flask)
└── static/
    ├── index.html      # la page
    ├── style.css       # le style
    └── script.js       # envoi des liens + rafraîchissement de l'état
API
Méthode	Route	Rôle
GET	/	Sert la page index.html
GET	/etat	Renvoie l'état complet en JSON
POST	/ajouter	Ajoute un lien à la file

GET /etat

json
{
  "statut": "libre",
  "file": ["https://exemple.com/a", "https://exemple.com/b"],
  "logs": ["ligne 1", "ligne 2"]
}

POST /ajouter

Corps : {"lien": "https://exemple.com/a"} Réponse : {"ok": true, ...}

Test sans la page :

bash
curl -X POST http://127.0.0.1:5000/ajouter \
  -H "Content-Type: application/json" \
  -d '{"lien": "https://exemple.com/a"}'
Le script externe

Pour chaque lien, le worker lance :

python complet_site.py "<lien>"

Ce que le serveur attend de ce script :

il reçoit le lien en premier argument (sys.argv[1])
tout ce qu'il écrit sur la sortie standard (print) est affiché dans la console de la page
il se termine quand le traitement est fini (le code de sortie est enregistré dans les logs du conteneur)
il est lancé dans un processus séparé : s'il plante, le worker continue avec le lien suivant

Exemple minimal pour tester l'interface sans le vrai script (à enregistrer sous complet_site.py, à côté de app.py) :

python
import sys
import time

lien = sys.argv[1]

for i in range(1, 6):
    print(f"[{i}/5] traitement de {lien}", flush=True)
    time.sleep(1)

print("terminé", flush=True)

Pense à flush=True (ou à la variable PYTHONUNBUFFERED=1) : sans ça, Python regroupe les print quand sa sortie est redirigée, et la console de la page se remplit par à-coups.

Installation locale
bash
git clone <url-du-depot>
cd <dossier>

python3 -m venv venv
source venv/bin/activate        # Windows : venv\Scripts\activate
pip install -r requirements.txt

python app.py

Puis ouvre http://127.0.0.1:5000 (ou http://<ip-de-la-machine>:5000 depuis un autre appareil du réseau).

Utilise bien http:// et pas https:// : le serveur ne gère pas le chiffrement, et certains navigateurs ajoutent https:// tout seuls.

Déploiement avec Docker (exemple TrueNAS Scale)

Pas besoin d'écrire un Dockerfile : une image Python officielle suffit, avec le dossier du projet monté dans le conteneur. Dans Applications → Discover Apps → Install via YAML :

yaml
services:
  site-liens:
    image: python:3.12-slim
    working_dir: /app
    command: sh -c "pip install --no-cache-dir -r requirements.txt && python app.py"
    environment:
      PYTHONUNBUFFERED: "1"
    ports:
      - "9500:5000"
    volumes:
      - /chemin/vers/le/projet:/app
      # ajoute ici les dossiers dont ton script a besoin
    restart: unless-stopped

Puis http://<ip-du-nas>:9500.

Quelques points à retenir :

app.run(host="0.0.0.0", ...) est indispensable dans un conteneur, sinon le serveur n'est pas joignable de l'extérieur
les chemins vus par le script sont ceux du conteneur : monte les dossiers dont il a besoin au même chemin qu'attendu par ton script
le code est lu au démarrage : redémarre l'application après chaque modification de app.py
pour déboguer : docker logs -f <nom-du-conteneur>
Comment ça marche
Le worker est une boucle dans un threading.Thread(daemon=True). Il attend (time.sleep(1)) tant que la file est vide, puis retire le premier lien avec file.pop(0) et traite les suivants un par un.
Le script est lancé avec subprocess.Popen, sortie standard et erreurs fusionnées. Le worker lit sa sortie ligne par ligne, au fur et à mesure.
Les logs sont stockés dans une collections.deque(maxlen=20) : les anciennes lignes disparaissent d'elles-mêmes. On l'envoie en liste (list(logs)) car jsonify ne sait pas sérialiser une deque.
La page ne garde aucune donnée : toutes les 2 secondes, script.js appelle /etat et redessine le statut, la file et la console. C'est le serveur qui fait foi.
Limites actuelles

Ce projet est conçu pour un usage personnel sur un réseau local de confiance.

Aucune authentification : toute personne qui accède à la page peut envoyer des liens. Ne l'expose pas sur Internet.
L'état est en mémoire : redémarrer le serveur vide la file et les logs.
Pas de bouton d'arrêt : un traitement bloqué bloque la file jusqu'au redémarrage de l'application.
La validation des liens se fait seulement dans le navigateur (type="url"). Le serveur ne vérifie pas encore que le lien commence par http.
Les liens sont affichés avec innerHTML dans la file : à remplacer par textContent si la page devait un jour être ouverte à des utilisateurs non fiables.
Serveur de développement Flask (avertissement affiché au démarrage) : suffisant ici, pas pour de la production.
Idées d'amélioration
Validation des liens côté serveur et message de retour dans la page
Bouton « annuler le traitement en cours » (proc.terminate())
Délai maximum par traitement
Affichage du lien en cours de traitement
Historique des traitements terminés
Passer de l'interrogation toutes les 2 secondes à Server-Sent Events
Stack

Python 3 · Flask · HTML / CSS / JavaScript · Docker