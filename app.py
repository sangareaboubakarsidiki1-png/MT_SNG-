# app.py - CORRIGÉ MT-SNG
# Rôle : 1. Exposer Flask pour Render (pour ne pas couper)
#        2. Lancer le bot MT-SNG en fond, tout seul, même avec gunicorn

import threading
import time

# 1. On récupère Flask depuis main.py
from main import flask_app as app

# 2. On lance le bot en fond, UNE SEULE FOIS
_bot_lance = False

def lancer_bot_en_fond():
    global _bot_lance
    if _bot_lance:
        return
    _bot_lance = True
    print("[app.py] Lancement du bot MT-SNG en fond...", flush=True)
    try:
        from main import main
        # On lance main() dans un thread pour ne pas bloquer Flask
        t = threading.Thread(target=main, daemon=True)
        t.start()
        print("[app.py] Bot MT-SNG lancé en fond ✅", flush=True)
    except Exception as e:
        print(f"[app.py] ERREUR lancement bot : {e}", flush=True)

# Dès que Render importe app.py, on lance le bot
lancer_bot_en_fond()

if __name__ == "__main__":
    # Si tu lances en local : python app.py
    lancer_bot_en_fond()
    # On garde Flask en vie
    app.run(host="0.0.0.0", port=10000)
