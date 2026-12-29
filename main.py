# main.py - MT-SNG - VERSION FINALE - 07:00, 12:00, 18:00 + 22:00
import os
import time
import datetime

try:
    from zoneinfo import ZoneInfo
    FUSEAU_ABIDJAN = ZoneInfo("Africa/Abidjan")
except Exception:
    FUSEAU_ABIDJAN = None

TOKEN = os.getenv("TELEGRAM_TOKEN", "")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

def heure_abidjan_str():
    if FUSEAU_ABIDJAN:
        return datetime.datetime.now(FUSEAU_ABIDJAN).strftime("%H:%M")
    return datetime.datetime.now().strftime("%H:%M")

def date_abidjan_str():
    # CORRECTION : Date Abidjan, pas UTC
    if FUSEAU_ABIDJAN:
        return datetime.datetime.now(FUSEAU_ABIDJAN).strftime("%Y-%m-%d")
    return datetime.date.today().strftime("%Y-%m-%d")

def envoyer_telegram(texte, image=None):
    try:
        import urllib.request, json
        if image and os.path.exists(image):
            import uuid
            boundary = uuid.uuid4().hex
            with open(image, "rb") as f:
                data_img = f.read()
            body = b""
            body += f"--{boundary}\r\n".encode()
            body += f'Content-Disposition: form-data; name="chat_id"\r\n\r\n{CHAT_ID}\r\n'.encode()
            body += f"--{boundary}\r\n".encode()
            body += f'Content-Disposition: form-data; name="photo"; filename="coupon.png"\r\nContent-Type: image/png\r\n\r\n'.encode()
            body += data_img + b"\r\n"
            body += f"--{boundary}\r\n".encode()
            body += f'Content-Disposition: form-data; name="caption"\r\n\r\n{texte}\r\n'.encode()
            body += f"--{boundary}--\r\n".encode()
            req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/sendPhoto", data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
            with urllib.request.urlopen(req, timeout=30) as r:
                print(f"[main] Telegram photo : {r.status}", flush=True)
            return
        data = json.dumps({"chat_id": CHAT_ID, "text": texte}).encode("utf-8")
        req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/sendMessage", data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"[main] Telegram texte : {r.status}", flush=True)
    except Exception as e:
        print(f"[main] Erreur Telegram : {e}", flush=True)

def envoyer_coupons(heure):
    try:
        from mt_sng_cerveau import generer_coupons_et_images
        from database import charger_memoire, sauvegarder_memoire
        memoire = charger_memoire()
        coupons, images = generer_coupons_et_images(memoire, seuil_min=30)
        if not coupons:
            envoyer_telegram(f"⚽ MT-SNG {heure}\n\nAucun match dans les 24h, avec nos profils et seuil 30%+.\nOn ne force pas, on attend le prochain.\n\nMT-SNG - Il se souvient, il n'oublie jamais")
            return
        preds = memoire.get("predictions", [])
        for idx, c in enumerate(coupons):
            texte = f"⚽ MT-SNG - Coupon {idx+1}/{len(coupons)} - {heure} - {c.get('niveau','PRUDENT')} - Mise / 2 - Joue petit\n\n🏟️ {c.get('domicile')} vs {c.get('exterieur')}\n🏆 Championnat : {c.get('championnat','')}\n📅 Date : {c.get('date','')} - 🕗 Heure : {c.get('heure','')} Abidjan\n🎯 Profil : {c.get('profil','')} - Retournement\n📊 Score : {c.get('score_final',0)}% - {c.get('niveau','')}\n📊 V1 {c.get('pct_V1',0)}% - N {c.get('pct_N',0)}% - V2 {c.get('pct_V2',0)}%\n🧠 Raison : {c.get('raison','')}\n📝 Détail : {c.get('niveau_detail','')}\n\nMT-SNG - Il se souvient, il n'oublie jamais"
            img = images[idx] if idx < len(images) else None
            envoyer_telegram(texte, image=img)
            preds.append({"domicile": c.get("domicile"), "exterieur": c.get("exterieur"), "profil": c.get("profil"), "resultat": None, "date": c.get("date")})
        memoire["predictions"] = preds
        sauvegarder_memoire(memoire)
    except Exception as e:
        print(f"[main] Erreur envoyer_coupons : {e}", flush=True)

def boucle():
    print(f"[MT-SNG] MT-SNG demarre - Il se souvient, il n'oublie jamais", flush=True)
    print(f"[MT-SNG] Heures coupons : ['07:00', '12:00', '18:00'] - Apprentissage : 22:00 - Heure Abidjan", flush=True)
    envoyer_telegram("✅ MT-SNG en ligne\n\nJe suis pret.\n07:00, 12:00, 18:00 = Coupons\n22:00 = J'apprends, Vrai / Faux, fin\n\nMT-SNG - Il se souvient, il n'oublie jamais")
    deja_fait = set()
    while True:
        try:
            h = heure_abidjan_str()
            auj = date_abidjan_str()
            cle = f"{auj}-{h}"
            if h in ["07:00", "12:00", "18:00"] and cle not in deja_fait:
                print(f"[main] Coupons {h}", flush=True)
                envoyer_coupons(h)
                deja_fait.add(cle)
            if h == "22:00" and cle not in deja_fait:
                print(f"[main] Apprentissage 22:00", flush=True)
                try:
                    from mt_sng_cerveau import apprendre_22h
                    msg = apprendre_22h()
                    envoyer_telegram(f"📚 MT-SNG 22:00 - Apprentissage\n\n{msg}\n\nMT-SNG - Il se souvient, il n'oublie jamais")
                except Exception as e:
                    print(f"[main] Erreur apprentissage : {e}", flush=True)
                deja_fait.add(cle)
            time.sleep(60)
        except Exception as e:
            print(f"[main] Erreur boucle : {e}", flush=True)
            time.sleep(60)

if __name__ == "__main__":
    boucle()
