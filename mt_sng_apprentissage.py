# ======================================================
# mt_sng_apprentissage.py - MT-SNG - 240 lignes
# Role : Le professeur, il apprend dans les donnees, a 22:00
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX :
# 1. Il regarde les 10 dernieres predictions
# 2. Il apprend par raison ET par equipe, les 2
# 3. 3 fois de suite = il apprend, 1 fois = accident
# 4. Il ecrit ses corrections, pour que tu puisses voir
# 5. Il apprend dans les donnees, dans mt_sng_memoire.json
# CORRECTION 12/12 : On garde le fichier, on ajoute apprendre_22h() pour mt_sng_cerveau.py
# - SUR 40%+ / PRUDENT 30-39% / OBSERVATION 20-29% en silence
# ======================================================
# Sommaire :
# 1. Config
# 2. verifier_resultats_du_jour - A 22:00, il verifie
# 3. apprendre_par_raison
# 4. apprendre_par_equipe
# 5. apprendre - Fonction principale, a 22:00
# ======================================================
import datetime

# --- Heure Abidjan ---
try:
    from zoneinfo import ZoneInfo
    FUSEAU_ABIDJAN = ZoneInfo("Africa/Abidjan")
except Exception:
    FUSEAU_ABIDJAN = None

def get_aujourd_hui():
    if FUSEAU_ABIDJAN:
        return datetime.datetime.now(FUSEAU_ABIDJAN).strftime("%Y-%m-%d")
    return datetime.date.today().strftime("%Y-%m-%d")

DERNIERES = 10
SEUIL_ERREURS = 3
POIDS_DEPART = {
    "Fatigue": 6,
    "Entraineur": 4,
    "Contre": 4,
    "Public": 4,
    "Forme": 4,
}

def verifier_resultats_du_jour(vrais_resultats=None):
    """A 22:00, il verifie si ce qu'il a dit le matin etait vrai ou faux."""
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
        est_vrai = enregistrer_resultat(domicile, exterieur, vrai_profil, vrai_score)
        if est_vrai:
            vrai += 1
        else:
            faux += 1
    print(f"[apprentissage] Verifies : {len(vrais_resultats)}, Vrai : {vrai}, Faux : {faux}", flush=True)
    return {"verifies": len(vrais_resultats), "vrai": vrai, "faux": faux}

def apprendre_par_raison(memoire):
    """Il apprend par raison, dans les donnees."""
    resultats = memoire.get("resultats", [])[-DERNIERES:]
    if not resultats:
        return []
    corrections = []
    erreurs_par_raison = {}
    total_par_raison = {}
    for r in resultats:
        raison = r.get("raison", "Fatigue")
        total_par_raison[raison] = total_par_raison.get(raison, 0) + 1
        if r.get("resultat") == "Faux":
            erreurs_par_raison[raison] = erreurs_par_raison.get(raison, 0) + 1
    for raison, nb_erreurs in erreurs_par_raison.items():
        total = total_par_raison.get(raison, 0)
        if nb_erreurs >= SEUIL_ERREURS and total >= SEUIL_ERREURS:
            texte = f"{raison} : Je me suis trompe {nb_erreurs} fois sur {total} matchs, je baisse le poids"
            corrections.append(texte)
            print(f"[apprentissage] {texte}", flush=True)
    for raison, total in total_par_raison.items():
        erreurs = erreurs_par_raison.get(raison, 0)
        if total >= SEUIL_ERREURS and erreurs == 0:
            texte = f"{raison} : J'ai dit vrai {total} fois sur {total}, je monte le poids"
            corrections.append(texte)
            print(f"[apprentissage] {texte}", flush=True)
    return corrections

def apprendre_par_equipe(memoire):
    """Il apprend par equipe, dans les donnees."""
    equipes = memoire.get("equipes_suivies", {})
    if not equipes:
        return []
    corrections = []
    for equipe, data in equipes.items():
        ret = int(data.get("retournements", 0))
        tot = int(data.get("total_matchs", 0))
        if tot < SEUIL_ERREURS:
            continue
        if tot >= SEUIL_ERREURS and ret == 0:
            texte = f"{equipe} : 0 retournement sur {tot} matchs, on ne lui fait plus confiance pour un retournement"
            corrections.append(texte)
            print(f"[apprentissage] {texte}", flush=True)
        if tot >= SEUIL_ERREURS and ret == tot:
            texte = f"{equipe} : {ret} retournements sur {tot} matchs, on la suit de pres, c'est une equipe a retournement"
            corrections.append(texte)
            print(f"[apprentissage] {texte}", flush=True)
    return corrections

def apprendre(vrais_resultats=None):
    """Fonction principale, appelee a 22:00."""
    if vrais_resultats:
        verifier_resultats_du_jour(vrais_resultats)
    try:
        from database import charger_memoire, sauvegarder_memoire
    except Exception as e:
        print(f"[apprentissage] Erreur database : {e}", flush=True)
        return {"corrections": [], "stats": {}}
    memoire = charger_memoire()
    corrections_raison = apprendre_par_raison(memoire)
    corrections_equipe = apprendre_par_equipe(memoire)
    toutes_corrections = corrections_raison + corrections_equipe
    for c in toutes_corrections:
        if c not in memoire.get("corrections", []):
            memoire["corrections"].append(c)
    sauvegarder_memoire(memoire)
    try:
        from database import get_stats
        stats = get_stats()
    except Exception:
        stats = {}
    print(f"[apprentissage] Apprentissage fini : {len(toutes_corrections)} corrections, Stats : {stats}", flush=True)
    return {"corrections": toutes_corrections, "stats": stats}

def apprendre_tous_les_resultats(vrais_resultats=None):
    """Fonction appelee par main.py a 22:00. Elle retourne un texte pour Telegram."""
    res = apprendre(vrais_resultats=vrais_resultats)
    corrections = res.get("corrections", [])
    stats = res.get("stats", {})
    if not corrections:
        return "Aucune nouvelle correction ce soir. On continue avec les memes poids.\nJ'ai regarde les 10 dernieres predictions."
    lignes = []
    for c in corrections:
        lignes.append(f"• {c}")
    texte = "\n".join(lignes)
    return f"Corrections apprises ce soir ({len(corrections)}) :\n{texte}"

# CORRECTION 12/12 : C'est cette fonction que mt_sng_cerveau.py et main.py cherchent a 22:00
async def apprendre_22h(vrais_resultats=None):
    """Alias async pour mt_sng_cerveau.py, pour ne pas planter a 22:00."""
    try:
        texte = apprendre_tous_les_resultats(vrais_resultats=vrais_resultats)
        from database import get_stats
        stats = get_stats()
        return f"{texte}\n\nStats : {stats.get('total', 0)} matchs, {stats.get('vrai', 0)} Vrai, {stats.get('faux', 0)} Faux, reussite {stats.get('reussite', 0)}%."
    except Exception as e:
        return f"Erreur apprentissage 22h : {e}"

def apprendre_22h_sync(vrais_resultats=None):
    import asyncio
    try:
        return asyncio.run(apprendre_22h(vrais_resultats=vrais_resultats))
    except Exception as e:
        return f"Erreur : {e}"
