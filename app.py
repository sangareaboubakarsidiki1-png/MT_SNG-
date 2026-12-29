# app.py - MT-SNG - Render
import threading
import traceback
from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return "MT-SNG en vie", 200

@app.route("/health")
def health():
    return "OK", 200

def lancer_bot():
    try:
        print("app.py: lancement main.boucle()", flush=True)
        import main
        main.boucle()
    except Exception as e:
        print(f"app.py ERREUR bot: {e}", flush=True)
        traceback.print_exc()

threading.Thread(target=lancer_bot, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
