# ======================================================
# database.py - MT-SNG - MEMOIRE
# Role : La memoire, il se souvient, il n'oublie jamais
# ======================================================
import os
import json
import datetime

try:
    from zoneinfo import ZoneInfo
    FUSEAU_ABIDJAN = ZoneInfo("Africa/Abidjan")
except Exception:
    FUSEAU_ABIDJAN = None

def heure_abidjan_str():
    if FUSEAU_ABIDJAN:
        return datetime.datetime.now(FUSEAU_ABIDJAN).strftime("%Y-%m-%d %H:%M")
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

FICHIER_MEMOIRE = "mt_sng_memoire.json"
MAX_PREDICTIONS = 100
MAX_ERREURS = 50
MAX_CORRECTIONS = 20

def memoire_vide():
    return {
        "equipes_suivies": {},
        "predictions": [],
        "resultats": [],
        "erreurs": [],
        "corrections": [],
        "stats": {"total": 0, "vrai": 0, "faux": 0},
        "toggles": {},
    }

def charger_memoire():
    if not os.path.exists(FICHIER_MEMOIRE):
        return memoire_vide()
    try:
        with open(FICHIER_MEMOIRE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return memoire_vide()
        vide = memoire_vide()
        for cle in vide:
            if cle not in data:
                data[cle] = vide[cle]
        return data
    except Exception as e:
        print(f"[database] Erreur chargement : {e}", flush=True)
        return memoire_vide()

def nettoyer_memoire(memoire):
    try:
        if len(memoire.get("predictions", [])) > MAX_PREDICTIONS:
            memoire["predictions"] = memoire["predictions"][-MAX_PREDICTIONS:]
        if len(memoire.get("erreurs", [])) > MAX_ERREURS:
            memoire["erreurs"] = memoire["erreurs"][-MAX_ERREURS:]
        if len(memoire.get("corrections", [])) > MAX_CORRECTIONS:
            memoire["corrections"] = memoire["corrections"][-MAX_CORRECTIONS:]
    except Exception:
        pass
    return memoire

def sauvegarder_memoire(memoire):
    try:
        memoire = nettoyer_memoire(memoire)
        with open(FICHIER_MEMOIRE, "w", encoding="utf-8") as f:
            json.dump(memoire, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"[database] Erreur sauvegarde : {e}", flush=True)
        return False

def get_memoire():
    return charger_memoire()

def enregistrer_prediction(prediction):
    memoire = charger_memoire()
    now = heure_abidjan_str()
    pourcent = prediction.get("pourcent", prediction.get("prob", prediction.get("score_final", prediction.get("confiance", 50.0))))
    try:
        pourcent = float(pourcent)
    except Exception:
        pourcent = 50.0
    niveau = prediction.get("niveau", "")
    if not niveau:
        if pourcent >= 40:
            niveau = "SUR"
        elif pourcent >= 30:
            niveau = "PRUDENT"
        elif pourcent >= 20:
            niveau = "OBSERVATION"
        else:
            niveau = "JETER"
    item = {
        "date": now,
        "domicile": prediction.get("domicile", "-"),
        "exterieur": prediction.get("exterieur", "-"),
        "profil": prediction.get("profil", prediction.get("htft", "-")),
        "raison": prediction.get("raison", "Fatigue"),
        "confiance": prediction.get("confiance", 50.0),
        "score_final": prediction.get("score_final", 50.0),
        "pourcent": pourcent,
        "prob": pourcent,
        "niveau": niveau,
        "resultat": "En attente",
    }
    memoire["predictions"].append(item)
    for equipe in [item["domicile"], item["exterieur"]]:
        if equipe and equipe != "-":
            if equipe not in memoire["equipes_suivies"]:
                memoire["equipes_suivies"][equipe] = {"retournements": 0, "total_matchs": 0}
    sauvegarder_memoire(memoire)
    return True

def enregistrer_resultat(domicile, exterieur, vrai_profil, vrai_score=""):
    memoire = charger_memoire()
    now = heure_abidjan_str()
    trouve = None
    for p in reversed(memoire["predictions"]):
        if p.get("domicile") == domicile and p.get("exterieur") == exterieur:
            if p.get("resultat") == "En attente":
                trouve = p
                break
    if not trouve:
        return False
    predit = str(trouve.get("profil", "")).strip().upper()
    vrai = str(vrai_profil).strip().upper()
    est_vrai = (predit == vrai)
    trouve["resultat"] = "Vrai" if est_vrai else "Faux"
    trouve["vrai_profil"] = vrai
    trouve["vrai_score"] = vrai_score
    trouve["date_resultat"] = now
    memoire["resultats"].append({
        "date": now,
        "domicile": domicile,
        "exterieur": exterieur,
        "predit": predit,
        "vrai": vrai,
        "resultat": trouve["resultat"],
        "raison": trouve.get("raison", "-"),
        "niveau": trouve.get("niveau", "-"),
        "pourcent": trouve.get("pourcent", 0),
    })
    memoire["stats"]["total"] += 1
    if est_vrai:
        memoire["stats"]["vrai"] += 1
    else:
        memoire["stats"]["faux"] += 1
    for equipe in [domicile, exterieur]:
        if equipe in memoire["equipes_suivies"]:
            memoire["equipes_suivies"][equipe]["total_matchs"] += 1
            if est_vrai:
                memoire["equipes_suivies"][equipe]["retournements"] += 1
    sauvegarder_memoire(memoire)
    return True

def enregistrer_erreur(message, fichier=""):
    memoire = charger_memoire()
    memoire["erreurs"].append({
        "date": heure_abidjan_str(),
        "message": str(message)[:500],
        "fichier": fichier,
    })
    sauvegarder_memoire(memoire)
    return True

def enregistrer_correction(description):
    memoire = charger_memoire()
    memoire["corrections"].append({
        "date": heure_abidjan_str(),
        "description": str(description)[:500],
    })
    sauvegarder_memoire(memoire)
    return True

def get_historique():
    memoire = charger_memoire()
    return memoire.get("predictions", [])

def get_stats():
    memoire = charger_memoire()
    return memoire.get("stats", {"total": 0, "vrai": 0, "faux": 0})

def get_toggle(cle):
    memoire = charger_memoire()
    return memoire.get("toggles", {}).get(cle, True)

def set_toggle(cle, valeur):
    memoire = charger_memoire()
    if "toggles" not in memoire:
        memoire["toggles"] = {}
    memoire["toggles"][cle] = bool(valeur)
    sauvegarder_memoire(memoire)
    return True
