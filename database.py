# ======================================================
# database.py - MT-SNG - 248 lignes
# Role : La memoire, il se souvient, il n'oublie jamais
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX :
# 1. JSON, pas SQLite, pour voir Vrai / Faux
# 2. C'est le bot qui fait tout seul, tu dors
# 3. Predictions + Resultats, pour savoir Vrai / Faux
# 4. Erreurs + Corrections, pour ne jamais refaire
# 5. Nettoyage auto, 100 max, pour ne jamais bourrer
# 6. Pas la liste des equipes, c'est l'endroit pour sa correction
# ======================================================
# Sommaire :
# 1. Config - Fichier JSON
# 2. charger / sauvegarder
# 3. enregistrer_prediction
# 4. enregistrer_resultat - Vrai / Faux
# 5. ajouter_erreur + ajouter_correction
# 6. get_historique + nettoyage
# ======================================================
import os
import json
import datetime

# ------------------------------------------------------
# 1. CONFIG - FICHIER JSON
# ------------------------------------------------------
# Fichier memoire, lisible sur GitHub, comme un carnet ouvert
FICHIER_MEMOIRE = "mt_sng_memoire.json"
# On garde que les 100 dernieres, pour ne jamais bourrer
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
        # Si le fichier est vide ou casse, on repart de vide
        if not isinstance(data, dict):
            return memoire_vide()
        # On complete les cles manquantes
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
        # Nettoyage avant de sauvegarder, pour ne jamais bourrer
        memoire = nettoyer_memoire(memoire)
        with open(FICHIER_MEMOIRE, "w", encoding="utf-8") as f:
            json.dump(memoire, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"[database] Erreur sauvegarde : {e}", flush=True)
        return False

# ------------------------------------------------------
# 3. ENREGISTRER PREDICTION - AVANT LE MATCH
# ------------------------------------------------------
def enregistrer_prediction(prediction):
    """
    Enregistre une prediction, avant le match.
    C'est le bot qui appelle ca a 07:00, 12:00, 18:00.
    Exemple : ASEC vs Africa, V1/2X, Fatigue, 62%
    """
    memoire = charger_memoire()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    item = {
        "date": now,
        "domicile": prediction.get("domicile", "-"),
        "exterieur": prediction.get("exterieur", "-"),
        "profil": prediction.get("profil", prediction.get("htft", "-")),
        "raison": prediction.get("raison", "Fatigue"),
        "confiance": prediction.get("confiance", 50.0),
        "score_final": prediction.get("score_final", 50.0),
        "resultat": "En attente",
    }
    memoire["predictions"].append(item)
    # On met a jour les equipes suivies, pour le calcul 50/50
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
    """
    Enregistre le vrai resultat, apres le match, a 23:00.
    C'est le bot qui appelle ca, tout seul, a 23:00.
    Il compare ce qu'il avait dit et ce qui s'est vraiment passe.
    Toi, tu peux ouvrir le JSON et voir Vrai / Faux.
    """
    memoire = charger_memoire()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    # On cherche la derniere prediction pour ce match
    trouve = None
    for p in reversed(memoire["predictions"]):
        if p.get("domicile") == domicile and p.get("exterieur") == exterieur:
            if p.get("resultat") == "En attente":
                trouve = p
                break
    if not trouve:
        # Pas de prediction, on ne peut pas comparer, on n'invente pas
        return False
    # On compare : Est-ce que le profil predit = vrai profil ?
    predit = str(trouve.get("profil", "")).strip().upper()
    vrai = str(vrai_profil).strip().upper()
    est_vrai = (predit == vrai)
    trouve["resultat"] = "Vrai" if est_vrai else "Faux"
    trouve["vrai_profil"] = vrai
    trouve["vrai_score"] = vrai_score
    trouve["date_resultat"] = now
    # On ajoute dans les resultats, pour l'historique
    memoire["resultats"].append({
        "date": now,
        "domicile": domicile,
        "exterieur": exterieur,
        "predit": predit,
        "vrai": vrai,
        "resultat": trouve["resultat"],
        "raison": trouve.get("raison", "-"),
    })
    # On met a jour les stats, pour savoir si il est bon
    memoire["stats"]["total"] += 1
    if est_vrai:
        memoire["stats"]["vrai"] += 1
    else:
        memoire["stats"]["faux"] += 1
    # On met a jour les equipes suivies
    for equipe in [domicile, exterieur]:
        if equipe in memoire["equipes_suivies"]:
            memoire["equipes_suivies"][equipe]["total_matchs"] += 1
            # Si c'etait un retournement, on ajoute 1
            if vrai in ["V1/V2", "V2/V1", "V1/2X", "V2/1X"]:
                memoire["equipes_suivies"][equipe]["retournements"] += 1
    # Si il s'est trompe, on ajoute une correction auto
    if not est_vrai:
        ajouter_correction_auto(memoire, trouve)
    sauvegarder_memoire(memoire)
    return est_vrai

# ------------------------------------------------------
# 5. ERREURS + CORRECTIONS - POUR NE JAMAIS REFAIRE
# ------------------------------------------------------
def ajouter_erreur(erreur):
    """
    Ajoute une erreur, pour ne jamais la refaire.
    Exemple : Konate = Liverpool, jamais Real
    C'est le bot qui appelle ca, ou toi si tu veux corriger.
    """
    if not erreur:
        return False
    memoire = charger_memoire()
    erreur = str(erreur).strip()
    if erreur not in memoire["erreurs"]:
        memoire["erreurs"].append(erreur)
    sauvegarder_memoire(memoire)
    return True

def ajouter_correction_auto(memoire, prediction):
    """Ajoute une correction auto, quand il s'est trompe."""
    raison = prediction.get("raison", "-")
    texte = f"{raison} : Je me suis trompe sur {prediction.get('domicile')} vs {prediction.get('exterieur')}, je baisse le poids"
    if texte not in memoire["corrections"]:
        memoire["corrections"].append(texte)

def ajouter_correction(texte):
    """Ajoute une correction manuelle, si toi tu veux corriger."""
    if not texte:
        return False
    memoire = charger_memoire()
    memoire["corrections"].append(str(texte).strip())
    sauvegarder_memoire(memoire)
    return True

# ------------------------------------------------------
# 6. GET HISTORIQUE + NETTOYAGE - POUR NE JAMAIS BOURRER
# ------------------------------------------------------
def get_historique_equipe(equipe):
    """Renvoie le % de retournements pour une equipe."""
    memoire = charger_memoire()
    data = memoire["equipes_suivies"].get(str(equipe), {})
    ret = int(data.get("retournements", 0))
    tot = int(data.get("total_matchs", 0))
    if tot <= 0:
        return 0.0, ret, tot
    pct = round(ret / tot * 100, 1)
    return pct, ret, tot

def get_stats():
    """Renvoie les stats : Total, Vrai, Faux, % reussite."""
    memoire = charger_memoire()
    stats = memoire.get("stats", {"total": 0, "vrai": 0, "faux": 0})
    total = int(stats.get("total", 0))
    vrai = int(stats.get("vrai", 0))
    if total <= 0:
        return {"total": 0, "vrai": 0, "faux": 0, "reussite": 0.0}
    reussite = round(vrai / total * 100, 1)
    return {"total": total, "vrai": vrai, "faux": int(stats.get("faux", 0)), "reussite": reussite}

def nettoyer_memoire(memoire):
    """
    Nettoyage auto, pour ne jamais bourrer.
    On garde que les 100 dernieres predictions, 50 erreurs, 20 corrections.
    On efface la plus vieille, on garde les recentes.
    C'est le bot qui fait ca tout seul, avant de sauvegarder.
    """
    if len(memoire.get("predictions", [])) > MAX_PREDICTIONS:
        memoire["predictions"] = memoire["predictions"][-MAX_PREDICTIONS:]
    if len(memoire.get("resultats", [])) > MAX_PREDICTIONS:
        memoire["resultats"] = memoire["resultats"][-MAX_PREDICTIONS:]
    if len(memoire.get("erreurs", [])) > MAX_ERREURS:
        memoire["erreurs"] = memoire["erreurs"][-MAX_ERREURS:]
    if len(memoire.get("corrections", [])) > MAX_CORRECTIONS:
        memoire["corrections"] = memoire["corrections"][-MAX_CORRECTIONS:]
    return memoire
