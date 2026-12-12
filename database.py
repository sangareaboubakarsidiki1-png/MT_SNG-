# ======================================================
# database.py - MT-SNG - 248 lignes
# Role : La memoire, il se souvient, il n'oublie jamais
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX GARDES :
# 1. JSON, pas SQLite, pour voir Vrai / Faux
# 2. C'est le bot qui fait tout seul, tu dors
# 3. Predictions + Resultats, pour savoir Vrai / Faux
# 4. Erreurs + Corrections, pour ne jamais refaire
# 5. Nettoyage auto, 100 max, pour ne jamais bourrer
# 6. Pas la liste des equipes, c'est l'endroit pour sa correction
# CORRECTION 12/12 : On sauve pourcent + niveau + OBSERVATION + Toggle Gris/Bleu
# ======================================================
# Sommaire :
# 1. Config - Fichier JSON
# 2. charger / sauvegarder
# 3. enregistrer_prediction
# 4. enregistrer_resultat - Vrai / Faux
# 5. Erreurs + Corrections
# 6. Get Historique + Nettoyage + Toggle
# ======================================================
import os
import json
import datetime

# --- Heure Abidjan ---
try:
    from zoneinfo import ZoneInfo
    FUSEAU_ABIDJAN = ZoneInfo("Africa/Abidjan")
except Exception:
    FUSEAU_ABIDJAN = None

def heure_abidjan_str():
    if FUSEAU_ABIDJAN:
        return datetime.datetime.now(FUSEAU_ABIDJAN).strftime("%Y-%m-%d %H:%M")
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

# ------------------------------------------------------
# 1. CONFIG - FICHIER JSON
# ------------------------------------------------------
FICHIER_MEMOIRE = "mt_sng_memoire.json"
MAX_PREDICTIONS = 100
MAX_ERREURS = 50
MAX_CORRECTIONS = 20

def memoire_vide():
    """Cree une memoire vide, si le fichier n'existe pas."""
    return {
        "equipes_suivies": {},
        "predictions": [],
        "resultats": [],
        "erreurs": [],
        "corrections": [],
        "stats": {"total": 0, "vrai": 0, "faux": 0},
        # CORRECTION : Toggle Gris OFF / Bleu ON, pour le bouton Activer
        "toggles": {},
    }

# ------------------------------------------------------
# 2. CHARGER / SAUVEGARDER - LE BOT FAIT TOUT SEUL
# ------------------------------------------------------
def charger_memoire():
    """Lit le JSON, si pas de fichier, il cree un vide."""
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

def sauvegarder_memoire(memoire):
    """Ecrit dans le JSON, c'est le bot qui ecrit, pas toi."""
    try:
        memoire = nettoyer_memoire(memoire)
        with open(FICHIER_MEMOIRE, "w", encoding="utf-8") as f:
            json.dump(memoire, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"[database] Erreur sauvegarde : {e}", flush=True)
        return False

# Alias pour cerveau.py
def get_memoire():
    return charger_memoire()

# ------------------------------------------------------
# 3. ENREGISTRER PREDICTION - AVANT LE MATCH
# ------------------------------------------------------
def enregistrer_prediction(prediction):
    """Enregistre une prediction, avant le match.
    CORRECTION : On sauve aussi pourcent + niveau + OBSERVATION.
    Meme les OBSERVATION 20-29% qu'on n'envoie pas, on les sauve, pour que le cerveau apprenne a 22:00."""
    memoire = charger_memoire()
    now = heure_abidjan_str()
    # CORRECTION : on recupere pourcent / niveau, sinon on calcule depuis score_final
    pourcent = prediction.get("pourcent", prediction.get("prob", prediction.get("score_final", prediction.get("confiance", 50.0))))
    try:
        pourcent = float(pourcent)
    except:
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

# ------------------------------------------------------
# 4. ENREGISTRER RESULTAT - APRES LE MATCH, VRAI / FAUX
# ------------------------------------------------------
def enregistrer_resultat(domicile, exterieur, vrai_profil, vrai_score=""):
    """Enregistre le vrai resultat, apres le match, a 22:00."""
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
        "date": now, "domicile": domicile, "exterieur": exterieur,
        "predit": predit, "vrai": vrai, "resultat": trouve["resultat"],
        "raison": trouve.get("raison", "-"),
        "niveau": trouve.get("niveau", "-"),
        "pourcent": trouve.get("pourcent", 0),
    })
    memoire["stats"]["total"] += 1
    if est_vrai:
        memoire["stats"]["vrai"] += 1
    else:
        memoire["stats"]["faux"] += 1
    for equipe in 
