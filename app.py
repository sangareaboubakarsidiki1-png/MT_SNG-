# app.py - CORRIGE MT-SNG
# Role :
# 1. Exposer Flask pour Render (pour ne pas couper)
# 2. Lancer le bot MT-SNG en fond, tout seul, meme avec gunicorn
import os
import threading

# 1. On recupere Flask depuis main.py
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
        print("[app.py] Bot MT-SNG lance en fond ✅", flush=True)
    except Exception as e:
        print(f"[app.py] ERREUR lancement bot : {e}", flush=True)

# Des que Render importe app.py, on lance le bot
lancer_bot_en_fond()

if __name__ == "__main__":
    # Si tu lances en local : python app.py
    # _bot_lance protege deja, on ne lance pas 2 fois
    lancer_bot_en_fond()
    # CORRECTION : On prend le PORT de Render, pas 10000 en dur, sinon Render dit "il dort"
    port = int(os.getenv("PORT", "10000"))
    print(f"[app.py] Flask sur port {port}", flush=True)
    app.run(host="0.0.0.0", port=port)
