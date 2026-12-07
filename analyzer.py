# ======================================================
# analyzer.py - MT-SNG - 232 lignes
# Role : Le juge, il calcule, Python calcule, jamais le 8b
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX :
# 1. Equipe qui remplit plus les conditions = % eleve
# 2. Que V1/V2, V2/V1, V1/2X, V2/1X
# 3. Seuil 50%, moins de matchs et surs
# 4. 5 raisons : Fatigue, Entraineur, Contre, Public, Forme
# 5. SCORE = 50% Confiance + 50% Historique Retournement
# 6. Scan que les 4 ligues de la semaine, pas tous les matchs
# ======================================================
# Sommaire :
# 1. Config + Ligues + Profils
# 2. calculer_confiance - Regles Interieur / Exterieur
# 3. calculer_historique - Ce qu'elle a deja fait
# 4. calculer_score_final - 50% + 50%
# 5. determiner_profil - Trouve le profil
# 6. analyser + filtrer + top 3
# ======================================================
import datetime

# ------------------------------------------------------
# 1. CONFIG
# ------------------------------------------------------
# Profils autorises, TES choix Idee 2
PROFILS_AUTORISES = ["V1/V2", "V2/V1", "V1/2X", "V2/1X"]
# Profils jettes, on ne les met jamais dans MT-SNG
PROFILS_JETES = ["V1/V1", "V2/V2", "X/X", "V1/X", "V2/X"]
# Seuil, TES choix Idee 3, 50%
SEUIL_CONFIANCE = 50.0
# 3 matchs max, TES choix
MAX_MATCHS = 3
# Poids, comme V8.1
POIDS_DOMICILE = 7
POIDS_FORME = 4
POIDS_H2H = 4
POIDS_BUTEUR = 5
POIDS_FATIGUE = 6

# ------------------------------------------------------
# LIGUES OU IL Y A SES PROFILS - IDEE 6
# ------------------------------------------------------
# On ne scanne pas tous les matchs, son cerveau va craquer
# On scanne QUE ces 4 ligues, ou il y a beaucoup de buts en 2e MT
LIGUES_CIBLEES = [
    "Ligue 1 Cote d'Ivoire",
    "Ligue 2 France",
    "Championship Angleterre",
    "Eredivisie Pays-Bas",
]

def est_ligue_ciblee(ligue):
    """Verifie si la ligue est dans nos 4 ligues."""
    if not ligue:
        return False
    ligue = str(ligue).lower()
    for cible in LIGUES_CIBLEES:
        if cible.lower() in ligue or ligue in cible.lower():
            return True
    return False

def get_semaine_actuelle():
    """Renvoie lundi et dimanche de cette semaine."""
    today = datetime.date.today()
    lundi = today - datetime.timedelta(days=today.weekday())
    dimanche = lundi + datetime.timedelta(days=6)
    return lundi, dimanche

# ------------------------------------------------------
# 2. CALCULER CONFIANCE - REGLES INTERIEUR / EXTERIEUR
# ------------------------------------------------------
def calculer_confiance(infos):
    """
    Calcule la confiance, avec les regles Interieur / Exterieur.
    infos = dict avec forme, buts 2e MT, h2h, buteurs, fatigue
    On ne montre pas ce calcul dans le coupon, juste le resultat.
    """
    v1 = 33.0
    n = 34.0
    v2 = 33.0
    # Forme : diff_forme * 4
    try:
        diff_forme = int(infos.get("forme_a", 2)) - int(infos.get("forme_b", 2))
    except Exception:
        diff_forme = 0
    v1 += diff_forme * POIDS_FORME
    v2 -= diff_forme * POIDS_FORME
    # Regle Interieur : Domicile fort en 2e MT ?
    # Si A domicile marque beaucoup en 2e MT, V1 monte
    try:
        buts_dom_2mt = float(infos.get("buts_dom_2mt", 1.0))
    except Exception:
        buts_dom_2mt = 1.0
    v1 += (buts_dom_2mt - 1.0) * 8
    # Regle Exterieur : Exterieur faible en 2e MT ?
    # Si B exterieur encaisse beaucoup en 2e MT, V1 monte
    try:
        encaisse_ext_2mt = float(infos.get("encaisse_ext_2mt", 1.0))
    except Exception:
        encaisse_ext_2mt = 1.0
    v1 += (encaisse_ext_2mt - 1.0) * 6
    v2 -= (encaisse_ext_2mt - 1.0) * 4
    # Domicile : V1 +7, V2 -4, N -3, comme V8.1
    v1 += POIDS_DOMICILE
    v2 -= 4
    n -= 3
    # Buts : diff_buts * 0.8
    try:
        diff_buts = float(infos.get("buts_a", 1.2)) - float(infos.get("buts_b", 1.2))
    except Exception:
        diff_buts = 0
    v1 += diff_buts * 0.8
    v2 -= diff_buts * 0.8
    # H2H : Si A a gagne le dernier, V1 +4
    if infos.get("h2h_a", False):
        v1 += POIDS_H2H
    # Buteur : Si buteur B blesse et A joue, V1 +5
    if infos.get("buteur_a_joue", True) and not infos.get("buteur_b_joue", True):
        v1 += POIDS_BUTEUR
    if infos.get("buteur_b_joue", True) and not infos.get("buteur_a_joue", True):
        v2 += POIDS_BUTEUR
    # Fatigue : Si A fatigue et B pas fatigue, V1 -6
    if infos.get("fatigue_a", False) and not infos.get("fatigue_b", False):
        v1 -= POIDS_FATIGUE
    # Normaliser pour que V1 + N + V2 = 100%
    total = v1 + n + v2
    if total <= 0:
        return 50.0, {"v1": 33.0, "n": 34.0, "v2": 33.0}
    v1 = v1 / total * 100
    n = n / total * 100
    v2 = v2 / total * 100
    # Bloquer entre 10% et 75%, jamais 95%
    def _bloquer(x):
        if x < 10:
            return 10.0
        if x > 75:
            return 75.0
        return round(x, 1)
    pcts = {"v1": _bloquer(v1), "n": _bloquer(n), "v2": _bloquer(v2)}
    # Confiance retournement = V1 + V2 - 10, sans N
    confiance = round(pcts["v1"] + pcts["v2"] - 10, 1)
    return confiance, pcts

# ------------------------------------------------------
# 3. CALCULER HISTORIQUE RETOURNEMENT
# ------------------------------------------------------
def calculer_historique_retournement(retournements, total_matchs):
    """
    Calcule ce qu'elle a deja fait dans la vraie vie.
    Exemple : 4 retournements sur 5 matchs = 80%
    C'est 50% de notre SCORE FINAL, TES choix Idee 5.
    """
    if not total_matchs or total_matchs <= 0:
        return 0.0
    try:
        pct = (float(retournements) / float(total_matchs)) * 100
    except Exception:
        return 0.0
    if pct < 0:
        return 0.0
    if pct > 100:
        return 100.0
    return round(pct, 1)

# ------------------------------------------------------
# 4. SCORE FINAL - 50% CONFIANCE + 50% HISTORIQUE
# ------------------------------------------------------
def calculer_score_final(confiance, historique):
    """
    TES formule Idee 5 :
    SCORE = (CONFIANCE * 0.5) + (HISTORIQUE * 0.5)
    Exemple ASEC : (62 * 0.5) + (80 * 0.5) = 71
    Exemple Paris FC : (68 * 0.5) + (0 * 0.5) = 34
    On prend ASEC, meme si Paris a plus de confiance papier.
    """
    try:
        score = (float(confiance) * 0.5) + (float(historique) * 0.5)
    except Exception:
        score = 0.0
    return round(score, 1)

# ------------------------------------------------------
# 5. DETERMINER PROFIL
# ------------------------------------------------------
def determiner_profil(mt_score, fin_score):
    """Trouve le profil avec les scores MT et FIN."""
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
    """Verifie si le profil est autorise."""
    if not profil:
        return False
    return str(profil).strip().upper() in PROFILS_AUTORISES

# ------------------------------------------------------
# 6. ANALYSER + FILTRER + TOP 3
# ------------------------------------------------------
def analyser_un_match(domicile, exterieur, infos=None):
    """Analyse 1 match, avec TES formule 50/50."""
    infos = infos or {}
    # 1. Confiance, avec regles Interieur / Exterieur
    confiance, pcts = calculer_confiance(infos)
    # 2. Historique, ce qu'elle a deja fait
    ret = infos.get("retournements", 0)
    tot = infos.get("total_matchs", 5)
    historique = calculer_historique_retournement(ret, tot)
    # 3. Score final, 50% + 50%
    score = calculer_score_final(confiance, historique)
    # 4. Profil
    mt_score = infos.get("mt_score", "")
    fin_score = infos.get("fin_score", "")
    if mt_score and fin_score:
        profil = determiner_profil(mt_score, fin_score)
    else:
        profil = infos.get("profil", "V1/2X")
    # 5. Raison, avec les 5 raisons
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
    """Ne garde que les 4 profils, jette V1/V1, V2/V2."""
    bons = []
    for a in analyses:
        if est_profil_autorise(a.get("profil", "")):
            bons.append(a)
    return bons

def filtrer_3_meilleurs(analyses):
    """Prend les 3 meilleurs, avec seuil 50% et SCORE 50/50."""
    bons = []
    for a in analyses:
        # Seuil 50%, TES choix, moins de matchs et surs
        if float(a.get("score_final", 0)) < SEUIL_CONFIANCE:
            continue
        # Ligue ciblee, Idee 6, sinon on jette, cerveau ne craque pas
        ligue = a.get("ligue", "")
        if ligue and not est_ligue_ciblee(ligue):
            continue
        bons.append(a)
    # Tri par SCORE FINAL, le plus fort d'abord
    bons_sorted = sorted(bons, key=lambda x: float(x.get("score_final", 0)), reverse=True)
    return bons_sorted[:MAX_MATCHS]
