# ======================================================
# mt_sng_cerveau.py - MT-SNG - 260 lignes
# Role : Le cerveau qui assemble les coupons + apprend a 22:00
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX VERROUILLES :
# 1. 1 ou 2 matchs, on ne force pas a 3 - MAX_MATCHS = 2
# 2. SCORE = 50% Confiance + 50% Historique
# 3. Que 4 profils, pas de V1/V1, V2/V2
# 4. On check les ligues de la semaine + Coupe d'Europe
# 5. CORRECTION 12/12 : SUR 40%+, PRUDENT 30-39%, OBSERVATION 20-29% en silence
#    Avant tu avais 50% puis 40%, ca jetait les PRUDENT
# CORRECTION 08/12 : Ligue des Champions + 5 grands championnats
# CORRECTION 10/12 : Seuil_min pour parler avec main.py / mt_sng.py
# CORRECTION 12/12 : On ajoute apprendre_22h() qui manquait + import mt_sng au lieu de mt_sng_llm
# ======================================================
import datetime

BUT_MT_SNG = "Trouver 1 ou 2 matchs V1/V2, V2/V1, V1/2X, V2/1X"
LIGUES_CIBLEES = [
    "Ligue 1 Cote d'Ivoire", "Ligue 2 France", "Championship Angleterre",
    "Eredivisie Pays-Bas", "Ligue des Champions", "UEFA Champions League",
    "Champions League", "Europa League", "Ligue Europa", "Conference League",
    "Premier League", "La Liga", "Serie A", "Bundesliga", "Ligue 1 France", "Ligue 1",
]
PROFILS_AUTORISES = ["V1/V2", "V2/V1", "V1/2X", "V2/1X"]

# CORRECTION : SUR = 40%+, PRUDENT = 30%+, OBSERVATION = 20%+
SEUIL_SUR = 40.0
SEUIL_PRUDENT = 30.0
SEUIL_OBSERVATION = 20.0
SEUIL_CONFIANCE = 40.0  # Garde pour compatibilite = SEUIL_SUR
MAX_MATCHS = 2  # CORRECTION : 1 ou 2, on ne force pas a 3

def get_semaine_actuelle():
    today = datetime.date.today()
    lundi = today - datetime.timedelta(days=today.weekday())
    dimanche = lundi + datetime.timedelta(days=6)
    return lundi, dimanche

def est_ligue_ciblee(ligue):
    if not ligue:
        return False
    ligue_str = str(ligue).lower()
    for cible in LIGUES_CIBLEES:
        cible_low = cible.lower()
        if cible_low in ligue_str or ligue_str in cible_low:
            return True
        if "champions" in ligue_str and "champions" in cible_low:
            return True
        if "europa" in ligue_str and "europa" in cible_low:
            return True
    return False

def preparer_matchs_semaine(tous_matchs=None):
    if not tous_matchs:
        return []
    lundi, dimanche = get_semaine_actuelle()
    bons = []
    for m in tous_matchs:
        ligue = m.get("ligue", "")
        if ligue and not est_ligue_ciblee(ligue):
            continue
        date_str = str(m.get("date", ""))[:10]
        if date_str:
            try:
                d = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
                if not (lundi <= d <= dimanche):
                    continue
            except Exception:
                pass
        if not m.get("domicile") or not m.get("exterieur"):
            continue
        bons.append(m)
    return bons

def calculer_score_simple(domicile, exterieur, infos):
    score = 50.0
    raison = str(infos.get("raison", "")).lower()
    if "forme" in raison or "domicile" in raison or "fort" in raison:
        score += 10.0
    if "champions" in str(infos.get("ligue", "")).lower():
        score += 10.0
    if score > 78.0:
        score = 78.0
    if score < 50.0:
        score = 50.0
    return score

def analyser_tous_les_matchs(matchs_semaine, memoire=None):
    memoire = memoire or {}
    analyses = []
    # CORRECTION : ton vrai fichier c'est mt_sng.py, pas mt_sng_llm.py qui n'existe pas
    try:
        from mt_sng import analyser_un_match as llm_analyser
    except Exception:
        llm_analyser = None
    try:
        from analyzer import analyser_un_match as analyzer_analyser
    except Exception:
        analyzer_analyser = None
    for m in matchs_semaine:
        domicile = m.get("domicile", "-")
        exterieur = m.get("exterieur", "-")
        infos_llm = {}
        if llm_analyser:
            try:
                infos_llm = llm_analyser(domicile, exterieur, m)
            except Exception as e:
                print(f"[cerveau] Erreur LLM {domicile} vs {exterieur} : {e}", flush=True)
                infos_llm = {}
        infos = dict(m)
        if isinstance(infos_llm, dict):
            infos.update(infos_llm)
        analyse = None
        if analyzer_analyser:
            try:
                analyse = analyzer_analyser(domicile, exterieur, infos, memoire)
            except Exception as e:
                print(f"[cerveau] Erreur analyzer : {e}", flush=True)
                analyse = None
        if not analyse:
            score_simple = calculer_score_simple(domicile, exterieur, infos)
            profil = str(infos.get("profil", "V1/2X"))
            if profil.upper() not in PROFILS_AUTORISES:
                profil = "V1/2X"
            analyse = {
                "domicile": domicile, "exterieur": exterieur, "profil": profil,
                "raison": str(infos.get("raison", "Forme + Domicile + Niveau")),
                "confiance": score_simple, "historique": score_simple, "score_final": score_simple,
                "pourcent": float(score_simple), "prob": float(score_simple),
                "niveau": "PRUDENT" if score_simple >= 30 else "OBSERVATION",
                "ligue": m.get("ligue", ""), "date": m.get("date", ""),
                "score_mt": m.get("score_mt", "1-0"), "saison": m.get("saison", "2026-2027"),
            }
        analyses.append(analyse)
    return analyses

def choisir_3_meilleurs(analyses, seuil_min=None):
    """Garde pour compatibilite - maintenant 1 ou 2, pas 3."""
    return choisir_1_ou_2_meilleurs(analyses, seuil_min)

def choisir_1_ou_2_meilleurs(analyses, seuil_min=None):
    """CORRECTION : 1 ou 2 matchs, SUR 40%+ d'abord, puis PRUDENT 30-39%.
    OBSERVATION 20-29% : on ne l'envoie pas, on le garde pour apprendre."""
    if not analyses:
        return []
    # Si seuil_min est donne par mt_sng.py, on l'utilise, sinon PRUDENT 30%
    seuil = float(seuil_min) if seuil_min is not None else SEUIL_PRUDENT
    bons = []
    for a in analyses:
        profil = str(a.get("profil", "")).strip().upper()
        if profil not in PROFILS_AUTORISES:
            continue
        try:
            score = float(a.get("score_final", a.get("pourcent", 0)))
        except Exception:
            score = 0
        if score < seuil:
            continue
        if a.get("ligue") and not est_ligue_ciblee(a.get("ligue")):
            continue
        bons.append(a)
    bons_sorted = sorted(bons, key=lambda x: float(x.get("score_final", x.get("pourcent", 0))), reverse=True)
    return bons_sorted[:MAX_MATCHS]

def generer_coupons(matchs_semaine=None, memoire=None, seuil_min=None):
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
    meilleurs = choisir_1_ou_2_meilleurs(analyses, seuil_min=seuil_min)
    print(f"[cerveau] Meilleurs trouves : {len(meilleurs)} avec seuil {seuil_min or SEUIL_PRUDENT}", flush=True)
    try:
        from database import enregistrer_prediction
        for c in meilleurs:
            enregistrer_prediction(c)
    except Exception as e:
        print(f"[cerveau] Erreur enregistrement : {e}", flush=True)
    return meilleurs

def generer_coupons_et_images(matchs_semaine=None, memoire=None, seuil_min=None):
    """Generer les coupons + les images, pour main.py. Accepte seuil_min=40."""
    coupons = generer_coupons(matchs_semaine, memoire, seuil_min=seuil_min)
    if not coupons:
        return [], []
    try:
        from coupon import creer_images_tous_coupons
        images = creer_images_tous_coupons(coupons)
    except Exception as e:
        print(f"[cerveau] Erreur images : {e}", flush=True)
        images = []
    return coupons, images

# ------------------------------------------------------
# CORRECTION 12/12 : APPRENDRE A 22:00 - CA MANQUAIT
# mt_sng.py appelle apprendre_22h() a 22:00, avant ca n'existait pas
# ------------------------------------------------------
async def apprendre_22h():
    """A 22:00, on regarde les predictions En attente dans database.py.
    On compte Vrai / Faux par niveau SUR / PRUDENT / OBSERVATION.
    On ne dit plus 'Aucune correction' si on a des OBSERVATION."""
    try:
        from database import charger_memoire, get_stats
        memoire = charger_memoire()
        predictions = memoire.get("predictions", [])
        en_attente = [p for p in predictions if p.get("resultat") == "En attente"]
        stats = get_stats()
        # On compte par niveau, pour savoir si PRUDENT marche
        sur_total = sum(1 for p in predictions if p.get("niveau") == "SUR")
        prudent_total = sum(1 for p in predictions if p.get("niveau") == "PRUDENT")
        obs_total = sum(1 for p in predictions if p.get("niveau") == "OBSERVATION")
        if not predictions:
            return "Aucune prediction enregistree aujourd'hui. Je n'ai rien a apprendre, on attend demain."
        if en￼Enter# ======================================================
# mt_sng_cerveau.py - MT-SNG - 260 lignes
# Role : Le cerveau qui assemble les coupons + apprend a 22:00
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX VERROUILLES :
# 1. 1 ou 2 matchs, on ne force pas a 3 - MAX_MATCHS = 2
# 2. SCORE = 50% Confiance + 50% Historique
# 3. Que 4 profils, pas de V1/V1, V2/V2
# 4. On check les ligues de la semaine + Coupe d'Europe
# 5. CORRECTION 12/12 : SUR 40%+, PRUDENT 30-39%, OBSERVATION 20-29% en silence
#    Avant tu avais 50% puis 40%, ca jetait les PRUDENT
# CORRECTION 08/12 : Ligue des Champions + 5 grands championnats
# CORRECTION 10/12 : Seuil_min pour parler avec main.py / mt_sng.py
# CORRECTION 12/12 : On ajoute apprendre_22h() qui manquait + import mt_sng au lieu de mt_sng_llm
# ======================================================
import datetime

BUT_MT_SNG = "Trouver 1 ou 2 matchs V1/V2, V2/V1, V1/2X, V2/1X"
LIGUES_CIBLEES = [
    "Ligue 1 Cote d'Ivoire", "Ligue 2 France", "Championship Angleterre",
    "Eredivisie Pays-Bas", "Ligue des Champions", "UEFA Champions League",
    "Champions League", "Europa League", "Ligue Europa", "Conference League",
    "Premier League", "La Liga", "Serie A", "Bundesliga", "Ligue 1 France", "Ligue 1",
]
PROFILS_AUTORISES = ["V1/V2", "V2/V1", "V1/2X", "V2/1X"]

# CORRECTION : SUR = 40%+, PRUDENT = 30%+, OBSERVATION = 20%+
SEUIL_SUR = 40.0
SEUIL_PRUDENT = 30.0
SEUIL_OBSERVATION = 20.0
SEUIL_CONFIANCE = 40.0  # Garde pour compatibilite = SEUIL_SUR
MAX_MATCHS = 2  # CORRECTION : 1 ou 2, on ne force pas a 3

def get_semaine_actuelle():
    today = datetime.date.today()
    lundi = today - datetime.timedelta(days=today.weekday())
    dimanche = lundi + datetime.timedelta(days=6)
    return lundi, dimanche
st_ligue_ciblee(ligue):
    if not ligue:
        return False
    ligue_str = str(ligue).lower()
    for cible in LIGUES_CIBLEES:
        cible_low = cible.lower()
        if cible_low in ligue_str or ligue_str in cible_low:
            return True
        if "champions" in ligue_str and "champions" in cible_low:
            return True
        if "europa" in ligue_str and "europa" in cible_low:
            return True
    return False

def preparer_matchs_semaine(tous_matchs=None):
    if not tous_matchs:
        return []
    lundi, dimanche = get_semaine_actuelle()
    bons = []
    for m in tous_matchs:
        ligue = m.get("ligue", "")
        if ligue and not est_ligue_ciblee(ligue):
            continue
        date_str = str(m.get("date", ""))[:10]
        if date_str:
            try:
                d = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
                if not (lundi <= d <= dimanche):
                    continue
            except Exception:
                pass
        if not m.get("domicile") or not m.get("exterieur"):
            continue
        bons.append(m)
    return bons

def calculer_score_simple(domicile, exterieur, infos):
    score = 50.0
    raison = str(infos.get("raison", "")).lower()
    if "forme" in raison or "domicile" in raison or "fort" in raison:
        score += 10.0
    if "champions" in str(infos.get("ligue", "")).lower():
        score += 10.0
    if score > 78.0:
        score = 78.0
    if score < 50.0:
        score = 50.0
    return score

def analyser_tous_les_matchs(matchs_semaine, memoire=None):
    memoire = memoire or {}
    analyses = []
    # CORRECTION : ton vrai fichier c'est mt_sng.py, pas mt_sng_llm.py qui n'existe pas
    try:
        from mt_sng import analyser_un_match as llm_analyser
    except Exception:
        llm_analyser = None
    try:
        from analyzer import analyser_un_match as analyzer_analyser
    except Exception:
        analyzer_analyser = None
    for m in matchs_semaine:
        domicile = m.get("domicile", "-")
        exterieur = m.get("exterieur", "-")
        infos_llm = {}
        if llm_analyser:
            try:
                infos_llm = llm_analyser(domicile, exterieur, m)
            except Exception as e:
                print(f"[cerveau] Erreur LLM {domicile} vs {exterieur} : {e}", flush=True)
                infos_llm = {}
        infos = dict(m)
        if isinstance(infos_llm, dict):
            infos.update(infos_llm)
        analyse = None
        if analyzer_analyser:
            try:
                analyse = analyzer_analyser(domicile, exterieur, infos, memoire)
            except Exception as e:
                print(f"[cerveau] Erreur analyzer : {e}", flush=True)
                analyse = None
        if not analyse:
            score_simple = calculer_score_simple(domicile, exterieur, infos)
            profil = str(infos.get("profil", "V1/2X"))
            if profil.upper() not in PROFILS_AUTORISES:
                profil = "V1/2X"
            analyse = {
                "domicile": domicile, "exterieur": exterieur, "profil": profil,
                "raison": str(infos.get("raison", "Forme + Domicile + Niveau")),
                "confiance": score_simple, "historique": score_simple, "score_final": score_simple,
                "pourcent": float(score_simple), "prob": float(score_simple),
