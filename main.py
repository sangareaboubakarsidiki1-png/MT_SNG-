# main.py - MT-SNG - 07:00, 12:00, 18:00 + 22:00 Abidjan
import os, time, datetime, json, urllib.request, urllib.error
try:
    from zoneinfo import ZoneInfo
    FUSEAU_ABIDJAN = ZoneInfo("Africa/Abidjan")
except Exception:
    FUSEAU_ABIDJAN = None

TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
HEURES_COUPONS = ["07:00", "12:00", "18:00"]

def _maintenant():
    return datetime.datetime.now(FUSEAU_ABIDJAN) if FUSEAU_ABIDJAN else datetime.datetime.now()

def heure_abidjan_str():
    return _maintenant().strftime("%H:%M")

def date_abidjan_str():
    return _maintenant().strftime("%Y-%m-%d")

def _appel_telegram(methode, data=None, headers=None):
    req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/{methode}",
                                 data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"[main] Telegram {methode} : {r.status}", flush=True)
            return True
    except urllib.error.HTTPError as e:
        corps = e.read().decode("utf-8", "ignore")[:300]
        print(f"[main] Telegram {methode} REFUSE {e.code} : {corps}", flush=True)
        if e.code == 404:
            print("[main] 404 = TOKEN invalide. Verifie TELEGRAM_TOKEN sur Render, sans espace, sans 'bot' devant.", flush=True)
        if e.code == 400:
            print("[main] 400 = souvent CHAT_ID faux, ou bot pas demarre dans le chat (/start).", flush=True)
        return False
    except Exception as e:
        print(f"[main] Telegram {methode} erreur : {e}", flush=True)
        return False

def verifier_telegram():
    print(f"[main] TOKEN present : {bool(TOKEN)} (longueur {len(TOKEN)}), CHAT_ID present : {bool(CHAT_ID)}", flush=True)
    if not TOKEN or not CHAT_ID:
        print("[main] MANQUANT sur Render : TELEGRAM_TOKEN et/ou TELEGRAM_CHAT_ID", flush=True)
        return False
    return _appel_telegram("getMe")

def envoyer_telegram(texte, image=None):
    if not TOKEN or not CHAT_ID:
        print("[main] Envoi impossible, TOKEN/CHAT_ID manquant", flush=True)
        return False
    if image and os.path.exists(image):
        import uuid
        boundary = uuid.uuid4().hex
        with open(image, "rb") as f:
            data_img = f.read()
        legende = texte[:1000]
        body = b""
        body += f"--{boundary}\r\n".encode()
        body += f'Content-Disposition: form-data; name="chat_id"\r\n\r\n{CHAT_ID}\r\n'.encode()
        body += f"--{boundary}\r\n".encode()
        body += f'Content-Disposition: form-data; name="photo"; filename="coupon.png"\r\nContent-Type: image/png\r\n\r\n'.encode()
        body += data_img + b"\r\n"
        body += f"--{boundary}\r\n".encode()
        body += 'Content-Disposition: form-data; name="caption"\r\n\r\n'.encode()
        body += legende.encode("utf-8") + b"\r\n"
        body += f"--{boundary}--\r\n".encode()
        if _appel_telegram("sendPhoto", data=body,
                           headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}):
            return True
        print("[main] Photo refusee, je renvoie en texte", flush=True)
    data = json.dumps({"chat_id": CHAT_ID, "text": texte[:4000]}).encode("utf-8")
    return _appel_telegram("sendMessage", data=data, headers={"Content-Type": "application/json"})

def envoyer_coupons(heure):
    try:
        from mt_sng_cerveau import generer_coupons_et_images
        from database import charger_memoire, sauvegarder_memoire
        memoire = charger_memoire()
        coupons, images = generer_coupons_et_images(memoire, seuil_min=30)
        if not coupons:
            envoyer_telegram(f"MT-SNG {heure}\n\nAucun match dans les 24h au seuil 30%+.\n"
                             "On ne force pas, on attend le prochain.\n\n"
                             "MT-SNG - Il se souvient, il n'oublie jamais")
            return
        preds = memoire.get("predictions", [])
        deja = {(p.get("domicile"), p.get("exterieur"), p.get("date"), p.get("profil"))
                for p in preds}
        for idx, c in enumerate(coupons):
            texte = (f"MT-SNG - Coupon {idx+1}/{len(coupons)} - {heure} - {c.get('niveau','PRUDENT')}\n\n"
                     f"{c.get('domicile')} vs {c.get('exterieur')}\n"
                     f"Championnat : {c.get('championnat','')}\n"
                     f"Date : {c.get('date','')} - Heure : {c.get('heure','')} Abidjan\n"
                     f"Profil : {c.get('profil','')} - Retournement\n"
                     f"Indice : {c.get('score_final',0)}% - {c.get('niveau','')}\n"
                     f"V1 {c.get('pct_V1',0)}% - N {c.get('pct_N',0)}% - V2 {c.get('pct_V2',0)}%\n"
                     f"Raison : {c.get('raison','')}\n"
                     f"Detail : {c.get('niveau_detail','')}\n\n"
                     "MT-SNG - Il se souvient, il n'oublie jamais")
            img = images[idx] if idx < len(images) else None
            envoyer_telegram(texte, image=img)
            cle = (c.get("domicile"), c.get("exterieur"), c.get("date"), c.get("profil"))
            if cle not in deja:
                preds.append({"date": c.get("date"), "heure": c.get("heure"),
                              "domicile": c.get("domicile"), "exterieur": c.get("exterieur"),
                              "championnat": c.get("championnat", ""), "profil": c.get("profil"),
                              "raison": c.get("raison", ""), "niveau": c.get("niveau", ""),
                              "pourcent": c.get("score_final", 0), "prob": c.get("score_final", 0),
                              "confiance": c.get("confiance", c.get("score_final", 0)),
                              "score_final": c.get("score_final", 0), "resultat": "En attente"})
                deja.add(cle)
            else:
                print(f"[main] Prediction deja enregistree, pas de doublon : {cle}", flush=True)
        memoire["predictions"] = preds
        sauvegarder_memoire(memoire)
    except Exception as e:
        import traceback
        print(f"[main] Erreur envoyer_coupons : {e}", flush=True)
        traceback.print_exc()

def boucle():
    print("[MT-SNG] Demarre - Il se souvient, il n'oublie jamais", flush=True)
    print(f"[MT-SNG] Coupons {HEURES_COUPONS} - Apprentissage 22:00 - Abidjan, il est {heure_abidjan_str()}", flush=True)
    if verifier_telegram():
        envoyer_telegram("MT-SNG en ligne\n\nJe suis pret.\n07:00, 12:00, 18:00 = Coupons\n"
                         "22:00 = J'apprends, Vrai / Faux\n\nMT-SNG - Il se souvient, il n'oublie jamais")
    deja_fait = set()
    while True:
        try:
            h, auj = heure_abidjan_str(), date_abidjan_str()
            cle = f"{auj}-{h}"
            if h in HEURES_COUPONS and cle not in deja_fait:
                deja_fait.add(cle)
                print(f"[main] Coupons {h}", flush=True)
                envoyer_coupons(h)
            if h == "22:00" and cle not in deja_fait:
                deja_fait.add(cle)
                print("[main] Apprentissage 22:00", flush=True)
                try:
                    from mt_sng_cerveau import apprendre_22h
                    msg = apprendre_22h()
                    envoyer_telegram(f"MT-SNG 22:00 - Apprentissage\n\n{msg}\n\n"
                                     "MT-SNG - Il se souvient, il n'oublie jamais")
                except Exception as e:
                    print(f"[main] Erreur apprentissage : {e}", flush=True)
            deja_fait = {c for c in deja_fait if c.startswith(auj)}
            time.sleep(20)
        except Exception as e:
            print(f"[main] Erreur boucle : {e}", flush=True)
            time.sleep(20)

if __name__ == "__main__":
    boucle()
