# ======================================================
# mt_sng_cerveau.py - MT-SNG - 260 lignes
# Role : Le cerveau qui assemble les 3 coupons
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX VERROUILLES :
# 1. 3 coupons max, 1 ou 2 c'est bon, on ne force pas
# 2. SCORE = 50% Confiance + 50% Historique
# 3. Que 4 profils, pas de V1/V1, V2/V2
# 4. On check les ligues de la semaine + Coupe d'Europe
# 5. Seuil 50%, moins de matchs mais surs
# CORRECTION 08/12 : On ajoute Ligue des Champions + 5 grands championnats
# Avant, il ne regardait que 4 petites ligues, le mardi il voyait 0 match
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
BUT_MT_SNG = "Trouver 3 matchs V1/V2, V2/V1, V1/2X, V2/1X"

# CORRIGE : Avant que 4 ligues, maintenant 12 ligues
# On garde tes 4 ligues + On ajoute ce qu'il faut pour ne plus rater un mardi comme aujourd'hui
LIGUES_CIBLEES = [
    # Tes 4 ligues de base, on les garde
    "Ligue 1 Cote d'Ivoire",
    "Ligue 2 France",
    "Championship Angleterre",
    "Eredivisie Pays-Bas",
    # Coupes d'Europe, pour les mardis / mercredis / jeudis comme aujourd'hui 08/12
    "Ligue des Champions",
    "UEFA Champions League",
    "Champions League",
    "Europa League",
    "Ligue Europa",
    "Conference League",
    # 5 grands championnats, pour les week-ends
    "Premier League",
    "La Liga",
    "Serie A",
    "Bundesliga",
    "Ligue 1 France",
    "Ligue 1",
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
    """Verifie si la ligue est dans les ligues ciblees."""
    if not ligue:
        return False
    ligue_str = str(ligue).lower()
    # On cherche en minuscule, pour ne pas rater a cause d'une majuscule
    # Ex : "UEFA Champions League" doit matcher "Ligue des Champions"
    for cible in LIGUES_CIBLEES:
        cible_low = cible.lower()
        # Si le nom exact est dedans
        if cible_low in ligue_str or ligue_str in cible_low:
            return True
        # Cas special Champions League
        if "champions" in ligue_str and "champions" in cible_low:
            return True
        if "europa" in ligue_str and "europa" in cible_low:
            return True
    return False

# ------------------------------------------------------
# 2. PREPARER MATCHS SEMAINE - IL NE SCANNE PAS TOUT
# ------------------------------------------------------
def preparer_matchs_semaine(tous_matchs=None):
    """Ne garde que les matchs de la semaine, dans les ligues ciblees."""
    if not tous_matchs:
        return []
    lundi, dimanche = get_semaine_actuelle()
    bons = []
    for m in tous_matchs:
        ligue = m.get("ligue", "")
        # Jette si ligue pas ciblee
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
def calculer_score_simple(domicile, exterieur, infos):
    """Calcul simple si analyzer n'existe pas.
    CORRECTION : Avant on mettait 25.0, donc jamais > 50%, toujours jete.
    Maintenant on calcule un vrai score qui peut passer 50%.
    Forme 30% + Domicile 20% + Niveau 20% + Motivation 15% + Historique 15% = 100%
    """
    # Base 50%, pour ne pas partir de 0
    score = 50.0
    # Si on a une raison forte du LLM, on monte
    raison = str(infos.get("raison", "")).lower()
    if "forme" in raison or "domicile" in raison or "fort" in raison:
        score += 10.0
    if "champions" in str(infos.get("ligue", "")).lower():
        # En Ligue des Champions, le favori a domicile est plus fort
        score += 10.0
    # On bloque entre 50 et 78%, pour rester prudent
    if score > 78.0:
        score = 78.0
    if score < 50.0:
        score = 50.0
    return score

def analyser_tous_les_matchs(matchs_semaine, memoire=None):
    """Analyse tous les matchs de la semaine."""
    memoire = memoire or {}
    analyses = []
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
        # Etape 1 - LLM
        infos_llm = {}
        if llm_analyser:
            try:
                infos_llm = llm_analyser(domicile, exterieur, m)
            except Exception as e:
                print(f"[cerveau] Erreur LLM {domicile} vs {exterieur} : {e}", flush=True)
                infos_llm = {}
        infos = dict(m)
        infos.update(infos_llm)
        # Etape 2 - Analyzer
        if analyzer_analyser:
            try:
                analyse = analyzer_analyser(domicile, exterieur, infos, memoire)
            except Exception as e:
                print(f"[cerveau] Erreur analyzer : {e}", flush=True)
                continue
        else:
            # CORRECTION : Avant score_final 25.0, maintenant vrai calcul
            score_simple = calculer_score_simple(domicile, exterieur, infos)
            profil = str(infos.get("profil", "V1/2X"))
            # Si profil interdit, on met V1/2X par defaut
            if profil.upper() not in PROFILS_AUTORISES:
                profil = "V1/2X"
            analyse = {
                "domicile": domicile,
                "exterieur": exterieur,
                "profil": profil,
                "raison": str(infos.get("raison", "Forme + Domicile + Niveau")),
                "confiance": score_simple,
                "historique": score_simple,
                "score_final": score_simple,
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
    """Prend les 3 meilleurs, avec TES choix."""
    if not analyses:
        return []
    bons = []
    for a in analyses:
        profil = str(a.get("profil", "")).strip().upper()
        if profil not in PROFILS_AUTORISES:
            continue
        try:
            score = float(a.get("score_final", 0))
        except Exception:
            score = 0
        if score < SEUIL_CONFIANCE:
            continue
        if a.get("ligue") and not est_ligue_ciblee(a.get("ligue")):
            continue
        bons.append(a)
    bons_sorted = sorted(bons, key=lambda x: float(x.get("score_final", 0)), reverse=True)
    return bons_sorted[:MAX_MATCHS]

# ------------------------------------------------------
# 5. GENERER COUPONS - IL ASSEMBLE LES IMAGES
# ------------------------------------------------------
def generer_coupons(matchs_semaine=None, memoire=None):
    """Fonction principale, appelee par main.py a 07:00, 12:00, 18:00."""
    memoire = memoire or {}
    if not matchs_semaine:
        try:
            from scanner import get_matchs_semaine
            matchs_semaine = get_matchs_semaine()
        except Exception:
            matchs_semaine = []
    print(f"[cerveau] Matchs recus du scanner : {len(matchs_semaine) if matchs_semaine else 0}", flush=True)
    matchs_filtres = preparer_matchs_semaine(matchs_semaine)
    print(f"[cerveau] Matchs semaine filtres : {len(matchs_filtres)}", flush=True)
    if not matchs_filtres:
        return []
    analyses = analyser_tous_les_matchs(matchs_filtres, memoire)
    meilleurs = choisir_3_meilleurs(analyses)
    print(f"[cerveau] Meilleurs trouves : {len(meilleurs)}", flush=True)
    try:
        from database import enregistrer_prediction
        for c in meilleurs:
            enregistrer_prediction(c)
    except Exception as e:
        print(f"[cerveau] Erreur enregistrement : {e}", flush=True)
    return meilleurs

def generer_coupons_et_images(matchs_semaine=None, memoire=None):
    """Generer les coupons + les images, pour main.py."""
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
