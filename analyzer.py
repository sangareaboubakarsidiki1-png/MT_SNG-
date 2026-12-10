# ======================================================
# analyzer.py - MT-SNG - 232 lignes
# Role : Le juge, il calcule, Python calcule, jamais le 8b
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX :
# 1. Equipe qui remplit plus les conditions = % eleve
# 2. Que V1/V2, V2/V1, V1/2X, V2/1X
# 3. Seuil 50%, moins de matchs et surs, si rien a 50% on essaie a 40%
# 4. 5 raisons : Fatigue, Entraineur, Contre, Public, Forme
# 5. SCORE = 50% Confiance + 50% Historique Retournement
# 6. Scan que les ligues ciblees, pas tous les matchs
# CORRECTION 10/12 : 12 ligues comme scanner + cerveau, historique 50 si pas de donnees, accepte memoire
# ======================================================
import datetime

PROFILS_AUTORISES = ["V1/V2", "V2/V1", "V1/2X", "V2/1X"]
PROFILS_JETES = ["V1/V1", "V2/V2", "X/X", "V1/X", "V2/X"]
SEUIL_CONFIANCE = 50.0
MAX_MATCHS = 3
POIDS_DOMICILE = 7
POIDS_FORME = 4
POIDS_H2H = 4
POIDS_BUTEUR = 5
POIDS_FATIGUE = 6

# CORRIGE : Meme 12 ligues que scanner + cerveau
LIGUES_CIBLEES = [
    "Ligue 1 Cote d'Ivoire",
    "Ligue 2 France",
    "Championship Angleterre",
    "Eredivisie Pays-Bas",
    "Ligue des Champions",
    "UEFA Champions League",
    "Champions League",
    "Europa League",
    "Ligue Europa",
    "Conference League",
    "Premier League",
    "La Liga",
    "Serie A",
    "Bundesliga",
    "Ligue 1 France",
    "Ligue 1",
]

def est_ligue_ciblee(ligue):
    if not ligue:
        return False
    ligue = str(ligue).lower()
    for cible in LIGUES_CIBLEES:
        if cible.lower() in ligue or ligue in cible.lower():
            return True
        if "champions" in ligue and "champions" in cible.lower():
            return True
        if "europa" in ligue and "europa" in cible.lower():
            return True
    return False

def get_semaine_actuelle():
    today = datetime.date.today()
    lundi = today - datetime.timedelta(days=today.weekday())
    dimanche = lundi + datetime.timedelta(days=6)
    return lundi, dimanche

def calculer_confiance(infos):
    v1 = 33.0
    n = 34.0
    v2 = 33.0
    try:
        diff_forme = int(infos.get("forme_a", 2)) - int(infos.get("forme_b", 2))
    except Exception:
        diff_forme = 0
    v1 += diff_forme * POIDS_FORME
    v2 -= diff_forme * POIDS_FORME
    try:
        buts_dom_2mt = float(infos.get("buts_dom_2mt", 1.0))
    except Exception:
        buts_dom_2mt = 1.0
    v1 += (buts_dom_2mt - 1.0) * 8
    try:
        encaisse_ext_2mt = float(infos.get("encaisse_ext_2mt", 1.0))
    except Exception:
        encaisse_ext_2mt = 1.0
    v1 += (encaisse_ext_2mt - 1.0) * 6
    v2 -= (encaisse_ext_2mt - 1.0) * 4
    v1 += POIDS_DOMICILE
    v2 -= 4
    n -= 3
    try:
        diff_buts = float(infos.get("buts_a", 1.2)) - float(infos.get("buts_b", 1.2))
    except Exception:
        diff_buts = 0
    v1 += diff_buts * 0.8
    v2 -= diff_buts * 0.8
    if infos.get("h2h_a", False):
        v1 += POIDS_H2H
    if infos.get("buteur_a_joue", True) and not infos.get("buteur_b_joue", True):
        v1 += POIDS_BUTEUR
    if infos.get("buteur_b_joue", True) and not infos.get("buteur_a_joue", True):
        v2 += POIDS_BUTEUR
    if infos.get("fatigue_a", False) and not infos.get("fatigue_b", False):
        v1 -= POIDS_FATIGUE
    total = v1 + n + v2
    if total <= 0:
        return 50.0, {"v1": 33.0, "n": 34.0, "v2": 33.0}
    v1 = v1 / total * 100
    n = n / total * 100
    v2 = v2 / total * 100
    def _bloquer(x):
        if x < 10:
            return 10.0
        if x > 75:
            return 75.0
        return round(x, 1)
    pcts = {"v1": _bloquer(v1), "n": _bloquer(n), "v2": _bloquer(v2)}
    confiance = round(pcts["v1"] + pcts["v2"] - 10, 1)
    return confiance, pcts

def calculer_historique_retournement(retournements, total_matchs):
    """CORRIGE : Si pas de donnees, on met 50, pas 0, sinon on tue tous les nouveaux matchs."""
    if not total_matchs or total_matchs <= 0:
        return 50.0
    try:
        pct = (float(retournements) / float(total_matchs)) * 100
    except Exception:
        return 50.0
    if pct < 0:
        return 0.0
    if pct > 100:
        return 100.0
    return round(pct, 1)

def calculer_score_final(confiance, historique):
    try:
        score = (float(confiance) * 0.5) + (float(historique) * 0.5)
    except Exception:
        score = 0.0
    return round(score, 1)

def determiner_profil(mt_score, fin_score):
    if not mt_score or not fin_score:
        return "-"
    try:
        mt_dom, mt_ext = str(mt_score).split("-")
        fin_dom, fin_ext = str(fin_score).split("-")
        mt_dom = int(mt_dom)
        mt_ext = int(mt_ext)
        fin_dom = int(fin_dom)
        fin_ext = int(fin_ext)
    except Exception:
        return "-"
    if mt_dom > mt_ext:
        mt = "V1"
    elif mt_ext > mt_dom:
        mt = "V2"
    else:
        mt = "X"
    if fin_dom > fin_ext:
        fin = "V1"
    elif fin_ext > fin_dom:
        fin = "V2"
    else:
        fin = "X"
    return f"{mt}/{fin}"

def est_profil_autorise(profil):
    if not profil:
        return False
    return str(profil).strip().upper() in PROFILS_AUTORISES

# CORRIGE : Accepte memoire comme 4e argument, pour que cerveau ne plante pas
def analyser_un_match(domicile, exterieur, infos=None, memoire=None):
    infos = infos or {}
    # Si memoire donne l'historique d'une equipe, on l'utilise
    if memoire and isinstance(memoire, dict):
        equipes = memoire.get("equipes_suivies", {})
        # On prend l'equipe domicile si elle a deja joue
        data_dom = equipes.get(domicile, {})
        if data_dom.get("total_matchs", 0) > 0:
            infos["retournements"] = data_dom.get("retournements", 0)
            infos["total_matchs"] = data_dom.get("total_matchs", 0)
    confiance, pcts = calculer_confiance(infos)
    ret = infos.get("retournements", 0)
    tot = infos.get("total_matchs", 0)
    # CORRIGE : Si pas d'historique, on ne met pas 0, on met 50
    if not tot or tot == 0:
        historique = 50.0
    else:
        historique = calculer_historique_retournement(ret, tot)
    score = calculer_score_final(confiance, historique)
    mt_score = infos.get("mt_score", "")
    fin_score = infos.get("fin_score", "")
    if mt_score and fin_score:
        profil = determiner_profil(mt_score, fin_score)
    else:
        profil = infos.get("profil", "V1/2X")
    if profil not in PROFILS_AUTORISES:
        # Si profil interdit ou "-", on met V1/2X par defaut, on ne jette pas
        if profil == "-" or profil not in PROFILS_AUTORISES:
            profil = infos.get("profil", "V1/2X")
            if profil not in PROFILS_AUTORISES:
                profil = "V1/2X"
    raison = infos.get("raison", "Fatigue")
    if raison not in ["Fatigue", "Entraineur", "Contre", "Public", "Forme"]:
        raison = "Fatigue"
    return {
        "domicile": domicile,
        "exterieur": exterieur,
        "profil": profil,
        "htft": profil,
        "raison": raison,
        "confiance": confiance,
        "historique": historique,
        "score_final": score,
        "v1": pcts.get("v1"),
        "n": pcts.get("n"),
        "v2": pcts.get("v2"),
        "score_mt": mt_score or "1-0",
        "ligue": infos.get("ligue", ""),
        "saison": infos.get("saison", "2026-2027"),
    }

def filtrer_profils_retournements(analyses):
    bons = []
    for a in analyses:
        if est_profil_autorise(a.get("profil", "")):
            bons.append(a)
    return bons

def filtrer_3_meilleurs(analyses, seuil_min=None):
    seuil = float(seuil_min) if seuil_min is not None else SEUIL_CONFIANCE
    bons = []
    for a in analyses:
        if float(a.get("score_final", 0)) < seuil:
            continue
        ligue = a.get("ligue", "")
        if ligue and not est_ligue_ciblee(ligue):
            continue
        bons.append(a)
    bons_sorted = sorted(bons, key=lambda x: float(x.get("score_final", 0)), reverse=True)
    return bons_sorted[:MAX_MATCHS]
