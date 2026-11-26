from flask import Flask
from flask import send_from_directory
from flask import jsonify
from flask import request
from collections import deque
import time
import threading
import subprocess
import sys



def ttest(lien):
    global logs
    print("je marche ", lien)
    try:
        proc = subprocess.Popen(
            [sys.executable, "complet_site.py", lien],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            cwd="/app",
        )
        for ligne in proc.stdout:
            logs.append(ligne.rstrip())
            print("le for marche")
        proc.wait()
        print("voici les logs", logs)

    except Exception as e:
        print("Erreur : " + str(e))

file = []
statut = "libre"
logs = deque(maxlen=20)
app = Flask(__name__, static_folder="static", static_url_path="")

@app.route("/")

def demarage_site():
    return send_from_directory("static", "index.html")

@app.route("/etat")

def test_json_def():
    return jsonify({"file" : file,"statut" : statut, "logs" : list(logs)})

@app.route("/ajouter", methods=["POST"])

def recup_lien():
    recu = request.get_json()
    for cle, valeur in recu.items():
        if cle == "lien" :
            file.append(valeur)
            print(valeur)
    
        print(file)


    return jsonify({"liste": file,"statut": statut, "ok": True})

def worker():
    global statut
    while True:
        time.sleep(1)
        if len(file) != 0:
                statut = "ocuper"
                while len(file) > 0:
                     lien = file.pop(0)
                     ttest(lien)
        else:
                statut = "libre"

threading.Thread(target=worker, daemon=True).start()
app.run(host="0.0.0.0", port=5000)
