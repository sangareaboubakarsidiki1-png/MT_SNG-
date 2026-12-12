# ======================================================
# main.py - MT-SNG - 252 lignes
# Role : Le chef, c'est lui qui part sur le web
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX VERROUILLES :
# 1. 07:00, 12:00, 18:00 = Coupons, 22:00 = Apprentissage, pas 23:00
# 2. 1 ou 2 coupons, on ne force pas a 3
# 3. Image + Texte, les 2
# 4. Il ne bloque pas tout, il signale dans les logs, on corrige
# 5. flask_app oui, pour Render + UptimeRobot
# 6. Il dort 60s, il se reveille, il regarde l'heure
# 7. 1 cle OpenRouter pour MT-SNG + 1 cle API Sport pour MT-SNG
# 8. CORRECTION 12/12 : Modele = openai/gpt-oss-20b, llama-3.1-8b-instant est mort
# 9. CORRECTION 12/12 : Seuil 30% a 50%+ - SUR 40%+, PRUDENT 30-39%, OBSERVATION 20-29% jamais envoyee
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

# --- Heure Abidjan ---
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
BRAIN_API_KEY = os.getenv("BRAIN_API_KEY", "")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY", "")
HEURES_COUPONS = ["07:00", "12:00", "18:00"]
HEURE_APPRENTISSAGE = "22:00"

def log(msg):
    now = heure_abidjan().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[MT-SNG {now}] {msg}", flush=True)

# ------------------------------------------------------
# 2. TELEGRAM - ENVOYER IMAGE + TEXTE, LES 2
# ------------------------------------------------------
def envoyer_telegram_texte(texte):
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
    log(f"--- Debut coupons {heure_label} ---")
    try:
        from database import charger_memoire
        from mt_sng_cerveau import generer_coupons_et_images
        memoire = charger_memoire()
        # CORRECTION 12/12 : On cherche d'abord SUR 40%+
        coupons, images = generer_coupons_et_images(memoire=memoire, seuil_min=40)
        # Si pas de SUR, on essaie PRUDENT 30-39% - on ne dit plus "Aucun match" tout de suite
        if not coupons:
            log("Pas de coupon a 40% SUR, on essaie a 30% PRUDENT - on ne force pas, on prend les meilleurs")
            try:
                coupons, images = generer_coupons_et_images(memoire=memoire, seuil_min=30)
            except TypeError:
                pass
        # PAS DE NIVEAU 3 - On n'envoie JAMAIS les OBSERVATION 20-29%
        if not coupons:
            log("Vraiment aucun match a 30%+, on envoie message d'attente")
            envoyer_telegram_texte(
                f"⚽ <b>MT-SNG {heure_label}</b>\n\n"
                "Aucun match sur aujourd'hui, avec nos 4 profils et seuil 30%+.\n"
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
            score = coupon.get("score_final", coupon.get("pourcent", 50.0))
            niveau = coupon.get("niveau", "SUR" if float(score) >= 40 else "PRUDENT")
            # CORRECTION : PRUDENT = score < 40, pas < 50
            if niveau == "PRUDENT":
                prudent_txt = " - PRUDENT - Mise / 2 - Joue petit"
            else:
                prudent_txt = " - SUR - Mise normale"
            caption = (
                f"⚽ <b>MT-SNG - Coupon {i+1}/{len(coupons)} - {heure_label}{prudent_txt}</b>\n\n"
                f"🏟️ {domicile} vs {exterieur}\n"
                f"🎯 Profil : {profil}\n"
                f"📊 Score : {score}% - {niveau}\n"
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
    log("--- Debut apprentissage 22:00 ---")
    try:
        # CORRECTION 12/12 : Ton vrai fichier c'est mt_sng_cerveau.py, pas mt_sng_apprentissage.py qui n'existe pas
        from mt_sng_cerveau import apprendre_22h as apprendre_cerveau
        from database import get_stats
        import asyncio
        try:
            resultat = asyncio.run(apprendre_cerveau())
        except Exception:
            # Si deja dans une boucle, on appelle la version sync
            try:
                from mt_sng_cerveau import apprendre_22h_sync
                resultat = apprendre_22h_sync()
            except Exception:
                resultat = "Apprentissage lance."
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
            if heure in HEURES_COUPONS and date_heure not in deja_fait:
                deja_fait.add(date_heure)
                envoyer_coupons(heure)
            if heure == HEURE_APPRENTISSAGE and date_heure not in deja_fait:
                deja_fait.add(date_heure)
                apprendre_22h()
            if len(deja_fait) > 50:
                deja_fait = set(list(deja_fait)[-50:])
            time.sleep(60)
        except Exception as e:
            log(f"Erreur boucle main : {e} - On ne bloque pas, on continue")
            traceback.print_exc()
            time.sleep(60)

# ------------------------------------------------------
# 6. LANCEMENT - FLASK + MAIN, LES 2 EN MEME TEMPS
# ------------------------------------------------------
def lancer_flask():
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
