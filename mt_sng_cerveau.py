# ======================================================
# mt_sng_cerveau.py - MT-SNG - 242 lignes
# Role : Le cerveau qui assemble les 3 coupons
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX :
# 1. 3 coupons max, 1 ou 2 c'est bon, on ne force pas
# 2. SCORE = 50% Confiance + 50% Historique
# 3. Que 4 profils, pas de V1/V1, V2/V2
# 4. Que les 4 ligues de la semaine, pas tous les matchs
# 5. Seuil 50%, moins de matchs mais surs
# ======================================================
# Sommaire :
# 1. Config - Ligues, profils, but
# 2. preparer_matchs_semaine
# 3. analyser_tous_les_matchs
# 4. choisir_3_meilleurs
# 5. generer_coupons
# ======================================================
import datetime

# ------------------------------------------------------
# 1. CONFIG - IL CONNAIT SON BUT AVANT DE SCANNER
# ------------------------------------------------------
# Son but, son objectif, il le connait avant de scanner
BUT_MT_SNG = "Trouver 3 matchs V1/V2, V2/V1, V1/2X, V2/1X"
# Que les ligues ou il y a ses profils frequemment
LIGUES_CIBLEES = [
    "Ligue 1 Cote d'Ivoire",
    "Ligue 2 France",
    "Championship Angleterre",
    "Eredivisie Pays-Bas",
]
PROFILS_AUTORISES = ["V1/V2", "V2/V1", "V1/2X", "V2/1X"]
SEUIL_CONFIANCE = 50.0
MAX_MATCHS = 3

def get_semaine_actuelle():
    """Renvoie lundi et dimanche de cette semaine."""
    today = datetime.date.today()
    lundi = today - datetime.timedelta(days=today.weekday())
    dimanche = lundi + datetime.timedelta(days=6)
    return lundi, dimanche

def est_ligue_ciblee(ligue):
    """Verifie si la ligue est dans les 4 ligues."""
    if not ligue:
        return False
    return str(ligue) in LIGUES_CIBLEES

# ------------------------------------------------------
# 2. PREPARER MATCHS SEMAINE - IL NE SCANNE PAS TOUT
# ------------------------------------------------------
def preparer_matchs_semaine(tous_matchs=None):
    """
    Ne garde que les matchs de la semaine, dans les 4 ligues.
    Si tu scannes tous les matchs, ton cerveau craque.
    On scanne que 10 matchs, pas 100 matchs.
    """
    if not tous_matchs:
        return []
    lundi, dimanche = get_semaine_actuelle()
    bons = []
    for m in tous_matchs:
        ligue = m.get("ligue", "")
        # Jette si ligue pas ciblee, on ne reflechit meme pas
        if ligue and not est_ligue_ciblee(ligue):
            continue
        # Jette si pas dans la semaine
        date_str = str(m.get("date", ""))[:10]
        if date_str:
            try:
                d = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
                if not (lundi <= d <= dimanche):
                    continue
            except Exception:
                pass
        # Jette si pas de domicile ou exterieur
        if not m.get("domicile") or not m.get("exterieur"):
            continue
        bons.append(m)
    return bons

# ------------------------------------------------------
# 3. ANALYSER TOUS LES MATCHS - AVEC TES FORMULES
# ------------------------------------------------------
def analyser_tous_les_matchs(matchs_semaine, memoire=None):
    """
    Analyse tous les matchs de la semaine.
    Il appelle mt_sng_llm pour la raison, analyzer pour le score.
    """
    memoire = memoire or {}
    analyses = []
    # On importe ici, pour ne pas planter si un fichier manque
    try:
        from mt_sng_llm import analyser_un_match as llm_analyser
    except Exception:
        llm_analyser = None
    try:
        from analyzer import analyser_un_match as analyzer_analyser
    except Exception:
        analyzer_analyser = None
    for m in matchs_semaine:
        domicile = m.get("domicile", "-")
        exterieur = m.get("exterieur", "-")
        # Etape 1 - LLM, il trouve la raison
        infos_llm = {}
        if llm_analyser:
            try:
                infos_llm = llm_analyser(domicile, exterieur, m)
            except Exception as e:
                print(f"[cerveau] Erreur LLM {domicile} vs {exterieur} : {e}", flush=True)
                infos_llm = {}
        # On fusionne les infos du match + LLM
        infos = dict(m)
        infos.update(infos_llm)
        # Etape 2 - Analyzer, il calcule le score 50/50
        if analyzer_analyser:
            try:
                analyse = analyzer_analyser(domicile, exterieur, infos, memoire)
            except Exception as e:
                print(f"[cerveau] Erreur analyzer : {e}", flush=True)
                continue
        else:
            # Sans analyzer, on fait un calcul simple, on n'invente pas
            analyse = {
                "domicile": domicile,
                "exterieur": exterieur,
                "profil": str(infos.get("profil", "V1/2X")),
                "raison": str(infos.get("raison", "Forme")),
                "confiance": 50.0,
                "historique": 0.0,
                "score_final": 25.0,
                "ligue": m.get("ligue", ""),
                "date": m.get("date", ""),
                "score_mt": m.get("score_mt", "1-0"),
                "saison": m.get("saison", "2026-2027"),
            }
        analyses.append(analyse)
    return analyses

# ------------------------------------------------------
# 4. CHOISIR 3 MEILLEURS - AVEC TES CHOIX
# ------------------------------------------------------
def choisir_3_meilleurs(analyses):
    """
    Prend les 3 meilleurs, avec TES choix :
    - Que les 4 profils
    - Seuil 50%
    - Tri par score_final, le plus fort d'abord
    - 1 ou 2 c'est bon, on ne force pas a 3
    """
    if not analyses:
        return []
    bons = []
    for a in analyses:
        profil = str(a.get("profil", "")).strip().upper()
        # Jette si profil interdit, pas de V1/V1, V2/V2
        if profil not in PROFILS_AUTORISES:
            continue
        # Jette si score < 50%, moins de matchs mais surs
        try:
            score = float(a.get("score_final", 0))
        except Exception:
            score = 0
        if score < SEUIL_CONFIANCE:
            continue
        # Jette si ligue pas ciblee
        if a.get("ligue") and not est_ligue_ciblee(a.get("ligue")):
            continue
        bons.append(a)
    # Tri par score_final, le plus fort d'abord
    bons_sorted = sorted(bons, key=lambda x: float(x.get("score_final", 0)), reverse=True)
    # On prend 3 max, mais 1 ou 2 c'est bon
    return bons_sorted[:MAX_MATCHS]

# ------------------------------------------------------
# 5. GENERER COUPONS - IL ASSEMBLE LES IMAGES
# ------------------------------------------------------
def generer_coupons(matchs_semaine=None, memoire=None):
    """
    Fonction principale, appelee par main.py a 07:00, 12:00, 18:00.
    Elle fait : Preparer -> Analyser -> Choisir 3 -> Enregistrer
    Elle renvoie la liste des 3 coupons, prets pour coupon.py.
    """
    memoire = memoire or {}
    # Si pas de matchs, on essaie de charger depuis scanner
    if not matchs_semaine:
        try:
            from scanner import get_matchs_semaine
            matchs_semaine = get_matchs_semaine()
        except Exception:
            matchs_semaine = []
    # Etape 1 - Preparer, que les 4 ligues de la semaine
    matchs_filtres = preparer_matchs_semaine(matchs_semaine)
    print(f"[cerveau] Matchs semaine filtres : {len(matchs_filtres)}", flush=True)
    if not matchs_filtres:
        return []
    # Etape 2 - Analyser, avec LLM + Analyzer
    analyses = analyser_tous_les_matchs(matchs_filtres, memoire)
    # Etape 3 - Choisir les 3 meilleurs
    meilleurs = choisir_3_meilleurs(analyses)
    print(f"[cerveau] Meilleurs trouves : {len(meilleurs)}", flush=True)
    # Etape 4 - Enregistrer dans database, pour apprendre
    try:
        from database import enregistrer_prediction
        for c in meilleurs:
            enregistrer_prediction(c)
    except Exception as e:
        print(f"[cerveau] Erreur enregistrement : {e}", flush=True)
    return meilleurs

def generer_coupons_et_images(matchs_semaine=None, memoire=None):
    """
    Generer les coupons + les images, pour main.py.
    Elle renvoie les images, pretes pour Telegram.
    """
    coupons = generer_coupons(matchs_semaine, memoire)
    if not coupons:
        return [], []
    try:
        from coupon import creer_images_tous_coupons
        images = creer_images_tous_coupons(coupons)
    except Exception as e:
        print(f"[cerveau] Erreur images : {e}", flush=True)
        images = []
    return coupons, images
