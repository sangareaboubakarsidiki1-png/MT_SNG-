# database.py - MT-SNG - MEMOIRE
import os, json, datetime, urllib.request
try:
    from zoneinfo import ZoneInfo
    FUSEAU_ABIDJAN = ZoneInfo("Africa/Abidjan")
except Exception:
    FUSEAU_ABIDJAN = None

def heure_abidjan_str():
    if FUSEAU_ABIDJAN:
        return datetime.datetime.now(FUSEAU_ABIDJAN).strftime("%Y-%m-%d %H:%M")
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

FICHIER_MEMOIRE = os.getenv("MEMOIRE_PATH", "mt_sng_memoire.json")
UPSTASH_URL = os.getenv("UPSTASH_REDIS_REST_URL", "").rstrip("/")
UPSTASH_TOKEN = os.getenv("UPSTASH_REDIS_REST_TOKEN", "")
CLE_REDIS = "mt_sng_memoire"
MAX_PREDICTIONS, MAX_ERREURS, MAX_CORRECTIONS = 100, 50, 20

def memoire_vide():
    return {"equipes_suivies": {}, "predictions": [], "resultats": [],
            "erreurs": [], "corrections": [],
            "stats": {"total": 0, "vrai": 0, "faux": 0}, "toggles": {}}

def _redis(commande):
    if not UPSTASH_URL or not UPSTASH_TOKEN:
        return None
    req = urllib.request.Request(UPSTASH_URL, data=json.dumps(commande).encode(),
        headers={"Authorization": f"Bearer {UPSTASH_TOKEN}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode()).get("result")

def charger_memoire():
    try:
        brut = _redis(["GET", CLE_REDIS])
        if brut:
            data = json.loads(brut)
            vide = memoire_vide()
            for cle in vide:
                data.setdefault(cle, vide[cle])
            return data
    except Exception as e:
        print(f"[database] Redis lecture : {e}", flush=True)
    if not os.path.exists(FICHIER_MEMOIRE):
        return memoire_vide()
    try:
        with open(FICHIER_MEMOIRE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return memoire_vide()
        vide = memoire_vide()
        for cle in vide:
            data.setdefault(cle, vide[cle])
        return data
    except Exception as e:
        print(f"[database] Erreur chargement : {e}", flush=True)
        return memoire_vide()

def nettoyer_memoire(memoire):
    memoire["predictions"] = memoire.get("predictions", [])[-MAX_PREDICTIONS:]
    memoire["erreurs"] = memoire.get("erreurs", [])[-MAX_ERREURS:]
    memoire["corrections"] = memoire.get("corrections", [])[-MAX_CORRECTIONS:]
    return memoire

def sauvegarder_memoire(memoire):
    memoire = nettoyer_memoire(memoire)
    ok = False
    try:
        if _redis(["SET", CLE_REDIS, json.dumps(memoire, ensure_ascii=False)]) is not None:
            ok = True
    except Exception as e:
        print(f"[database] Redis ecriture : {e}", flush=True)
    try:
        tmp = FICHIER_MEMOIRE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(memoire, f, indent=2, ensure_ascii=False)
        os.replace(tmp, FICHIER_MEMOIRE)
        ok = True
    except Exception as e:
        print(f"[database] Erreur sauvegarde : {e}", flush=True)
    return ok

def get_memoire():
    return charger_memoire()

def enregistrer_prediction(prediction):
    memoire = charger_memoire()
    pourcent = prediction.get("pourcent", prediction.get("prob", prediction.get("score_final", prediction.get("confiance", 50.0))))
    try:
        pourcent = float(pourcent)
    except Exception:
        pourcent = 50.0
    niveau = prediction.get("niveau", "") or ("SUR" if pourcent >= 40 else "PRUDENT" if pourcent >= 30 else "OBSERVATION" if pourcent >= 20 else "JETER")
    item = {"date": heure_abidjan_str(), "domicile": prediction.get("domicile", "-"),
            "exterieur": prediction.get("exterieur", "-"),
            "profil": prediction.get("profil", prediction.get("htft", "-")),
            "raison": prediction.get("raison", "Fatigue"),
            "confiance": prediction.get("confiance", 50.0),
            "score_final": prediction.get("score_final", 50.0),
            "pourcent": pourcent, "prob": pourcent, "niveau": niveau, "resultat": "En attente"}
    memoire["predictions"].append(item)
    for equipe in [item["domicile"], item["exterieur"]]:
        if equipe and equipe != "-":
            memoire["equipes_suivies"].setdefault(equipe, {"retournements": 0, "total_matchs": 0})
    sauvegarder_memoire(memoire)
    return True

def enregistrer_resultat(domicile, exterieur, vrai_profil, vrai_score=""):
    memoire = charger_memoire()
    trouve = next((p for p in reversed(memoire["predictions"])
                   if p.get("domicile") == domicile and p.get("exterieur") == exterieur
                   and p.get("resultat") == "En attente"), None)
    if not trouve:
        return False
    predit, vrai = str(trouve.get("profil", "")).strip().upper(), str(vrai_profil).strip().upper()
    est_vrai = predit == vrai
    trouve.update({"resultat": "Vrai" if est_vrai else "Faux", "vrai_profil": vrai,
                   "vrai_score": vrai_score, "date_resultat": heure_abidjan_str()})
    memoire["resultats"].append({"date": heure_abidjan_str(), "domicile": domicile,
        "exterieur": exterieur, "predit": predit, "vrai": vrai, "resultat": trouve["resultat"],
        "raison": trouve.get("raison", "-"), "niveau": trouve.get("niveau", "-"),
        "pourcent": trouve.get("pourcent", 0)})
    memoire["stats"]["total"] += 1
    memoire["stats"]["vrai" if est_vrai else "faux"] += 1
    for equipe in [domicile, exterieur]:
        if equipe in memoire["equipes_suivies"]:
            memoire["equipes_suivies"][equipe]["total_matchs"] += 1
            if est_vrai:
                memoire["equipes_suivies"][equipe]["retournements"] += 1
    sauvegarder_memoire(memoire)
    return True

def enregistrer_erreur(message, fichier=""):
    memoire = charger_memoire()
    memoire["erreurs"].append({"date": heure_abidjan_str(), "message": str(message)[:500], "fichier": fichier})
    sauvegarder_memoire(memoire)
    return True

def enregistrer_correction(description):
    memoire = charger_memoire()
    memoire["corrections"].append({"date": heure_abidjan_str(), "description": str(description)[:500]})
    sauvegarder_memoire(memoire)
    return True

def get_historique():
    return charger_memoire().get("predictions", [])

def get_stats():
    return charger_memoire().get("stats", {"total": 0, "vrai": 0, "faux": 0})

def get_toggle(cle):
    return charger_memoire().get("toggles", {}).get(cle, True)

def set_toggle(cle, valeur):
    memoire = charger_memoire()
    memoire.setdefault("toggles", {})[cle] = bool(valeur)
    sauvegarder_memoire(memoire)
    return True
