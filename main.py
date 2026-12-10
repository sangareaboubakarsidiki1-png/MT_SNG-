# ======================================================
# main.py - MT-SNG - 252 lignes
# Role : Le chef, c'est lui qui part sur le web
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX VERROUILLES :
# 1. 07:00, 12:00, 18:00 = Coupons, 22:00 = Apprentissage, pas 23:00
# 2. 3 coupons max, 1 ou 2 c'est bon, on ne force pas
# 3. Image + Texte, les 2
# 4. Il ne bloque pas tout, il signale dans les logs, on corrige
# 5. flask_app oui, pour Render + UptimeRobot
# 6. Il dort 60s, il se reveille, il regarde l'heure
# 7. 1 cle OpenRouter pour MT-SNG + 1 cle API Sport pour MT-SNG
# 8. BRAIN_MODEL_PETIT = meta-llama/llama-3.1-8b-instant
# ======================================================
# Sommaire :
# 1. Config - Variables Render
# 2. Flask - Pour Render, pour ne pas dormir
# 3. Telegram - Envoyer image + texte
# 4. envoyer_coupons - 07:00, 12:00, 18:00
# 5. apprendre - 22:00, Vrai / Faux, fin
# 6. main - Boucle 60s
# ======================================================
import os
import time
import datetime
import traceback

# --- CORRIGE : Heure Abidjan ---
try:
    from zoneinfo import ZoneInfo
    FUSEAU_ABIDJAN = ZoneInfo("Africa/Abidjan")
except Exception:
    FUSEAU_ABIDJAN = None

def heure_abidjan():
    if FUSEAU_ABIDJAN:
        return datetime.datetime.now(FUSEAU_ABIDJAN)
    return datetime.datetime.now()

# Flask, pour que Render ne dise pas "il dort"
try:
    from flask import Flask
    flask_app = Flask(__name__)
    @flask_app.route("/")
    def home():
        return "MT-SNG en ligne - 07:00, 12:00, 18:00, 22:00 heure Abidjan"
    @flask_app.route("/health")
    def health():
        return "OK"
except Exception as e:
    print(f"[main] Flask pas dispo : {e}", flush=True)
    flask_app = None

# ------------------------------------------------------
# 1. CONFIG - VARIABLES RENDER
# ------------------------------------------------------
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
# On ne met jamais les cles en dur, que dans Render
BRAIN_API_KEY = os.getenv("BRAIN_API_KEY", "")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY", "")

# Heures MT-SNG, heure d'Abidjan
HEURES_COUPONS = ["07:00", "12:00", "18:00"]
HEURE_APPRENTISSAGE = "22:00"

def log(msg):
    """Affiche avec l'heure, pour voir dans Render, pour corriger."""
    now = heure_abidjan().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[MT-SNG {now}] {msg}", flush=True)

# ------------------------------------------------------
# 2. TELEGRAM - ENVOYER IMAGE + TEXTE, LES 2
# ------------------------------------------------------
def envoyer_telegram_texte(texte):
    """Envoie un texte simple sur Telegram."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        log("Telegram pas configure, on n'envoie pas")
        return False
    try:
        import requests
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        data = {"chat_id": TELEGRAM_CHAT_ID, "text": texte, "parse_mode": "HTML"}
        r = requests.post(url, data=data, timeout=20)
        log(f"Telegram texte : {r.status_code}")
        return r.status_code == 200
    except Exception as e:
        log(f"Erreur Telegram texte : {e} - On ne bloque pas, on continue")
        return False

def envoyer_telegram_image(image_path, caption):
    """Envoie une image coupon sur Telegram."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        log("Telegram pas configure, on n'envoie pas image")
        return False
    if not image_path or not os.path.exists(image_path):
        log(f"Image introuvable : {image_path} - On envoie texte a la place")
        return False
    try:
        import requests
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
        with open(image_path, "rb") as f:
            files = {"photo": f}
            data = {"chat_id": TELEGRAM_CHAT_ID, "caption": caption, "parse_mode": "HTML"}
            r = requests.post(url, files=files, data=data, timeout=30)
        log(f"Telegram image : {r.status_code}")
        return r.status_code == 200
    except Exception as e:
        log(f"Erreur Telegram image : {e} - On ne bloque pas, on continue")
        return False

# ------------------------------------------------------
# 3. ENVOYER COUPONS - 07:00, 12:00, 18:00
# ------------------------------------------------------
def envoyer_coupons(heure_label):
    """07:00, 12:00, 18:00 - Cerveau -> Coupons -> Images -> Telegram."""
    log(f"--- Debut coupons {heure_label} ---")
    try:
        from database import charger_memoire
        from mt_sng_cerveau import generer_coupons_et_images
        memoire = charger_memoire()
        coupons, images = generer_coupons_et_images(memoire=memoire)

        # CORRIGE : Si pas de coupon a 50%, on essaie a 40%, on ne dit plus "Aucun match" tout de suite
        if not coupons:
            log("Pas de coupon a 50%, on essaie a 40% - on ne force pas, on prend les meilleurs")
            try:
                coupons, images = generer_coupons_et_images(memoire=memoire, seuil_min=40)
            except TypeError:
                pass

        if not coupons:
            log("Vraiment aucun match, on envoie message d'attente")
            envoyer_telegram_texte(
                f"⚽ <b>MT-SNG {heure_label}</b>\n\n"
                "Aucun match sur aujourd'hui, avec nos 4 profils et seuil 40%.\n"
                "On ne force pas, on attend demain.\n\n"
                "MT-SNG - Il se souvient, il n'oublie jamais"
            )
            return False

        # On envoie chaque coupon, image + texte, les 2
        for i, coupon in enumerate(coupons):
            domicile = coupon.get("domicile", "-")
            exterieur = coupon.get("exterieur", "-")
            profil = coupon.get("profil", "-")
            raison = coupon.get("raison", "-")
            score = coupon.get("score_final", 50.0)
            prudent = " - PRUDENT" if score < 50 else ""
            caption = (
                f"⚽ <b>MT-SNG - Coupon {i+1}/{len(coupons)} - {heure_label}{prudent}</b>\n\n"
                f"🏟️ {domicile} vs {exterieur}\n"
                f"🎯 Profil : {profil}\n"
                f"📊 Score : {score}%\n"
                f"🧠 Raison : {raison}\n\n"
                "MT-SNG - Il se souvient, il n'oublie jamais"
            )
            image_path = images[i] if i < len(images) else None
            if image_path:
                ok = envoyer_telegram_image(image_path, caption)
                if not ok:
                    log("Image a echoue, on envoie texte")
                    envoyer_telegram_texte(caption)
            else:
                envoyer_telegram_texte(caption)
        log(f"Coupons envoyes : {len(coupons)}")
        return True
    except Exception as e:
        log(f"Erreur envoyer_coupons : {e} - On ne bloque pas, on signale, on corrige")
        traceback.print_exc()
        try:
            envoyer_telegram_texte(f"❌ MT-SNG Erreur {heure_label} : {e}")
        except Exception:
            pass
        return False

# ------------------------------------------------------
# 4. APPRENDRE - 22:00, VRAI / FAUX, FIN, PAS 23:00
# ------------------------------------------------------
def apprendre_22h():
    """22:00 - Verifier resultats -> Vrai / Faux -> Corriger -> Telegram."""
    log("--- Debut apprentissage 22:00 ---")
    try:
        from mt_sng_apprentissage import apprendre_tous_les_resultats
        from database import get_stats
        resultat = apprendre_tous_les_resultats()
        stats = get_stats()
        texte = (
            "🌙 <b>MT-SNG - Apprentissage 22:00</b>\n\n"
            f"📊 Total : {stats.get('total', 0)}\n"
            f"✅ Vrai : {stats.get('vrai', 0)}\n"
            f"❌ Faux : {stats.get('faux', 0)}\n"
            f"🎯 Reussite : {stats.get('reussite', 0)}%\n\n"
            f"{resultat}\n\n"
            "MT-SNG - Il se souvient, il n'oublie jamais"
        )
        envoyer_telegram_texte(texte)
        log("Apprentissage 22:00 termine")
        return True
    except Exception as e:
        log(f"Erreur apprendre_22h : {e} - On ne bloque pas, on signale, on corrige")
        traceback.print_exc()
        return False

# ------------------------------------------------------
# 5. MAIN - BOUCLE 60s + UPTIMEROBOT
# ------------------------------------------------------
def main():
    """Boucle : Il dort 60s, il se reveille, il regarde l'heure."""
    log("MT-SNG demarre - Il se souvient, il n'oublie jamais")
    log(f"Heures coupons : {HEURES_COUPONS} - Apprentissage : {HEURE_APPRENTISSAGE} - Heure Abidjan")
    envoyer_telegram_texte(
        "✅ <b>MT-SNG en ligne</b>\n\n"
        "Je suis pret.\n"
        "07:00, 12:00, 18:00 = Coupons\n"
        "22:00 = J'apprends, Vrai / Faux, fin\n\n"
        "MT-SNG - Il se souvient, il n'oublie jamais"
    )
    deja_fait = set()
    while True:
        try:
            now = heure_abidjan()
            heure = now.strftime("%H:%M")
            date_heure = now.strftime("%Y-%m-%d %H:%M")
            # Coupons 07:00, 12:00, 18:00
            if heure in HEURES_COUPONS and date_heure not in deja_fait:
                deja_fait.add(date_heure)
                envoyer_coupons(heure)
            # Apprentissage 22:00, pas 23:00
            if heure == HEURE_APPRENTISSAGE and date_heure not in deja_fait:
                deja_fait.add(date_heure)
                apprendre_22h()
            # Nettoyage, on garde que les 50 dernieres, pour ne pas bourrer
            if len(deja_fait) > 50:
                deja_fait = set(list(deja_fait)[-50:])
            time.sleep(60)
        except Exception as e:
            log(f"Erreur boucle main : {e} - On ne bloque pas, on continue")
            traceback.print_exc()
            time.sleep(60)

# ------------------------------------------------------
# 6. LANCEMENT - FLASK + MAIN, LES 2 EN MEME TEMPS
# Pour que Render passe en Live, pas en In progress
# ------------------------------------------------------
def lancer_flask():
    """Lance flask_app pour Render, pour passer en Live."""
    if flask_app is not None:
        try:
            port = int(os.getenv("PORT", "10000"))
            flask_app.run(host="0.0.0.0", port=port)
        except Exception as e:
            log(f"Erreur flask : {e}")

if __name__ == "__main__":
    import threading
    t = threading.Thread(target=lancer_flask, daemon=True)
    t.start()
    main()
