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
        print("app.py: lancement main.py", flush=True)
        import main
        if hasattr(main, "main"):
            main.main()
        elif hasattr(main, "demarrer"):
            main.demarrer()
        elif hasattr(main, "polling_secours"):
            main.polling_secours()
        else:
            print("app.py: main.py importe, pas de fonction main() trouvee", flush=True)
            print("Fonctions:", [x for x in dir(main) if not x.startswith("_")], flush=True)
    except Exception as e:
        print(f"app.py ERREUR bot: {e}", flush=True)
        traceback.print_exc()

threading.Thread(target=lancer_bot, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
