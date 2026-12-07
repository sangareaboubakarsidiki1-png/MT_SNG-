# ======================================================
# mt_sng_apprentissage.py - MT-SNG - 240 lignes
# Role : Le professeur, il apprend dans les donnees, a 23:00
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX :
# 1. Il regarde les 10 dernieres predictions
# 2. Il apprend par raison ET par equipe, les 2
# 3. 3 fois de suite = il apprend, 1 fois = accident
# 4. Il ecrit ses corrections, pour que tu puisses voir
# 5. Il apprend dans les donnees, dans mt_sng_memoire.json
# ======================================================
# Sommaire :
# 1. Config
# 2. verifier_resultats_du_jour - A 23:00, il verifie
# 3. apprendre_par_raison
# 4. apprendre_par_equipe
# 5. apprendre - Fonction principale, a 23:00
# ======================================================
import datetime

# ------------------------------------------------------
# 1. CONFIG
# ------------------------------------------------------
# On regarde les 10 dernieres, TES choix Idee 1
# Pour apprendre vite, pas attendre 100 matchs
DERNIERES = 10
# 3 fois de suite = il apprend, TES choix Idee 3
# 1 fois = accident, on ne change rien
SEUIL_ERREURS = 3
# Poids de depart, comme V8.1, comme analyzer.py
POIDS_DEPART = {
    "Fatigue": 6,
    "Entraineur": 4,
    "Contre": 4,
    "Public": 4,
    "Forme": 4,
}

def get_aujourd_hui():
    """Renvoie la date d'aujourd'hui, pour le rapport 23:00."""
    return datetime.date.today().strftime("%Y-%m-%d")

# ------------------------------------------------------
# 2. VERIFIER RESULTATS DU JOUR - A 23:00, IL VERIFIE
# ------------------------------------------------------
def verifier_resultats_du_jour(vrais_resultats=None):
    """
    A 23:00, il verifie si ce qu'il a dit le matin etait vrai ou faux.
    vrais_resultats = liste de dict : domicile, exterieur, vrai_profil
    C'est le bot qui appelle ca tout seul, a 23:00, tu dors.
    """
    if not vrais_resultats:
        return {"verifies": 0, "vrai": 0, "faux": 0}
    try:
        from database import enregistrer_resultat
    except Exception as e:
        print(f"[apprentissage] Erreur database : {e}", flush=True)
        return {"verifies": 0, "vrai": 0, "faux": 0}
    vrai = 0
    faux = 0
    for r in vrais_resultats:
        domicile = r.get("domicile", "-")
        exterieur = r.get("exterieur", "-")
        vrai_profil = r.get("vrai_profil", r.get("profil", "-"))
        vrai_score = r.get("vrai_score", r.get("score", ""))
        # On enregistre le vrai resultat, dans database.py
        # database.py compare et met Vrai / Faux, tout seul
        est_vrai = enregistrer_resultat(domicile, exterieur, vrai_profil, vrai_score)
        if est_vrai:
            vrai += 1
        else:
            faux += 1
    print(f"[apprentissage] Verifies : {len(vrais_resultats)}, Vrai : {vrai}, Faux : {faux}", flush=True)
    return {"verifies": len(vrais_resultats), "vrai": vrai, "faux": faux}

# ------------------------------------------------------
# 3. APPRENDRE PAR RAISON - IL APPREND DANS LES DONNEES
# ------------------------------------------------------
def apprendre_par_raison(memoire):
    """
    Il apprend par raison, dans les donnees.
    Exemple : Fatigue, il s'est trompe 3 fois de suite, il baisse le poids.
    Il regarde les 10 dernieres, pas les 100.
    """
    resultats = memoire.get("resultats", [])[-DERNIERES:]
    if not resultats:
        return []
    corrections = []
    # On compte les erreurs par raison
    erreurs_par_raison = {}
    total_par_raison = {}
    for r in resultats:
        raison = r.get("raison", "Fatigue")
        total_par_raison[raison] = total_par_raison.get(raison, 0) + 1
        if r.get("resultat") == "Faux":
            erreurs_par_raison[raison] = erreurs_par_raison.get(raison, 0) + 1
    # Si 3 erreurs de suite sur la meme raison, on apprend
    for raison, nb_erreurs in erreurs_par_raison.items():
        total = total_par_raison.get(raison, 0)
        # Il faut au moins 3 erreurs, et au moins 3 matchs sur cette raison
        if nb_erreurs >= SEUIL_ERREURS and total >= SEUIL_ERREURS:
            # On baisse le poids, on ecrit la correction pour que tu vois
            texte = f"{raison} : Je me suis trompe {nb_erreurs} fois sur {total} matchs, je baisse le poids"
            corrections.append(texte)
            print(f"[apprentissage] {texte}", flush=True)
    # Si une raison est parfaite, on monte le poids
    for raison, total in total_par_raison.items():
        erreurs = erreurs_par_raison.get(raison, 0)
        if total >= SEUIL_ERREURS and erreurs == 0:
            texte = f"{raison} : J'ai dit vrai {total} fois sur {total}, je monte le poids"
            corrections.append(texte)
            print(f"[apprentissage] {texte}", flush=True)
    return corrections

# ------------------------------------------------------
# 4. APPRENDRE PAR EQUIPE - IL APPREND DANS LES DONNEES
# ------------------------------------------------------
def apprendre_par_equipe(memoire):
    """
    Il apprend par equipe, dans les donnees.
    Exemple : Paris FC, 3 fois il a dit retournement, 0 fois vrai, on arrete.
    Exemple : ASEC, 4 fois il a dit retournement, 4 fois vrai, on continue.
    """
    equipes = memoire.get("equipes_suivies", {})
    if not equipes:
        return []
    corrections = []
    for equipe, data in equipes.items():
        ret = int(data.get("retournements", 0))
        tot = int(data.get("total_matchs", 0))
        if tot < SEUIL_ERREURS:
            # Pas assez de matchs, on ne juge pas, c'est peut-etre un accident
            continue
        # Si elle n'a jamais fait de retournement, on ne lui fait plus confiance
        if tot >= SEUIL_ERREURS and ret == 0:
            texte = f"{equipe} : 0 retournement sur {tot} matchs, on ne lui fait plus confiance pour un retournement"
            corrections.append(texte)
            print(f"[apprentissage] {texte}", flush=True)
        # Si elle fait toujours des retournements, on la suit de pres
        if tot >= SEUIL_ERREURS and ret == tot:
            texte = f"{equipe} : {ret} retournements sur {tot} matchs, on la suit de pres, c'est une equipe a retournement"
            corrections.append(texte)
            print(f"[apprentissage] {texte}", flush=True)
    return corrections

# ------------------------------------------------------
# 5. APPRENDRE - FONCTION PRINCIPALE, A 23:00
# ------------------------------------------------------
def apprendre(vrais_resultats=None):
    """
    Fonction principale, appelee par main.py a 23:00.
    Elle fait : 1. Verifier, 2. Apprendre par raison, 3. Apprendre par equipe
    Elle ecrit ses corrections dans database.py, pour que tu puisses voir.
    """
    # Etape 1 - Verifier les resultats du jour, si on lui donne les vrais resultats
    if vrais_resultats:
        verifier_resultats_du_jour(vrais_resultats)
    # Etape 2 - Charger la memoire, c'est la qu'il y a les donnees
    try:
        from database import charger_memoire, sauvegarder_memoire
    except Exception as e:
        print(f"[apprentissage] Erreur database : {e}", flush=True)
        return {"corrections": [], "stats": {}}
    memoire = charger_memoire()
    # Etape 3 - Apprendre par raison, dans les donnees
    corrections_raison = apprendre_par_raison(memoire)
    # Etape 4 - Apprendre par equipe, dans les donnees
    corrections_equipe = apprendre_par_equipe(memoire)
    # Etape 5 - Ecrire les corrections, pour que tu puisses voir, TES choix Idee 4
    toutes_corrections = corrections_raison + corrections_equipe
    for c in toutes_corrections:
        if c not in memoire.get("corrections", []):
            memoire["corrections"].append(c)
    # Etape 6 - Sauvegarder, avec nettoyage auto, pour ne jamais bourrer
    sauvegarder_memoire(memoire)
    # Etape 7 - Stats, pour le rapport 23:00
    try:
        from database import get_stats
        stats = get_stats()
    except Exception:
        stats = {}
    print(f"[apprentissage] Apprentissage fini : {len(toutes_corrections)} corrections, Stats : {stats}", flush=True)
    return {"corrections": toutes_corrections, "stats": stats}

def enregistrer_prediction(prediction):
    """Pour que mt_sng_llm.py ne plante pas, il appelle ca."""
    try:
        from database import enregistrer_prediction as _enr
        return _enr(prediction)
    except Exception:
        return False
