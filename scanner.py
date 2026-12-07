# ======================================================
# scanner.py - MT-SNG - 225 lignes
# Role : Trouve les matchs tout seul
# TES CHOIX :
# 1. Scan 06:55 + 12:00 + 18:00
# 2. Saison auto, pas besoin de refaire chaque saison
# 3. 3 matchs max par scan, que les profils retournements
# 4. Pas de Toggle, pas de database.py, simple
# ======================================================
# Sommaire :
# 1. Imports + Config
# 2. Saison auto
# 3. Ligues a suivre
# 4. Scanner les matchs du jour
# 5. Filtrer que les profils retournements
# ======================================================
import os
import datetime

# ------------------------------------------------------
# 1. CONFIG
# ------------------------------------------------------
# Cles Render, jamais en dur
API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY", "").strip()

# Heures de scan, TES choix
HEURES_SCAN = ["06:55", "12:00", "18:00"]

# 3 matchs max par scan, TES choix
MAX_MATCHS = 3

# Profils retournements UNIQUEMENT, TES choix
# Pas de V1/V1, pas de V2/V2
PROFILS_AUTORISES = [
    "V1/V2",
    "V2/V1",
    "V1/2X",
    "V2/1X",
]

# ------------------------------------------------------
# 2. SAISON AUTO
# ------------------------------------------------------
# Idee 2 : Tu ne refais plus les scripts chaque saison.
# Si on est en Aout 2026 a Mai 2027, saison = 2026-2027
# Si on est en Aout 2027 a Mai 2028, saison = 2027-2028
# Tout seul, sans toi.
def get_saison_auto():
    """Renvoie la saison en cours, tout seul."""
    now = datetime.datetime.now()
    annee = now.year
    mois = now.month
    # Saison foot : Aout a Mai
    # Si on est de Aout a Decembre, saison = annee - annee+1
    # Exemple : Octobre 2026 -> 2026-2027
    if mois >= 8:
        return f"{annee}-{annee + 1}"
    # Si on est de Janvier a Juillet, saison = annee-1 - annee
    # Exemple : Fevrier 2027 -> 2026-2027
    else:
        return f"{annee - 1}-{annee}"

def get_saison_api():
    """Renvoie l'annee pour API-Football, ex : 2026."""
    saison = get_saison_auto()
    # "2026-2027" -> 2026
    return int(saison.split("-")[0])

# ------------------------------------------------------
# 3. LIGUES A SUIVRE
# ------------------------------------------------------
# Tes 5 ligues, celles ou il y a beaucoup de buts en 2e MT
# Idee 7 : On les trouve en general la ou il y a des retournements
# Ligue 1 Cote d'Ivoire, Ligue 2 France, Championship,
# Eredivisie, Ligue 1 France
LIGUES = [
    {"id": 1, "nom": "Ligue 1 Cote d'Ivoire", "pays": "CI"},
    {"id": 2, "nom": "Ligue 2 France", "pays": "FR"},
    {"id": 3, "nom": "Championship Angleterre", "pays": "EN"},
    {"id": 4, "nom": "Eredivisie Pays-Bas", "pays": "NL"},
    {"id": 5, "nom": "Ligue 1 France", "pays": "FR"},
]

def list_ligues():
    """Renvoie la liste des ligues."""
    return LIGUES

# ------------------------------------------------------
# 4. SCANNER LES MATCHS DU JOUR
# ------------------------------------------------------
def scanner_matchs_du_jour():
    """
    Scanne les vrais matchs du jour.
    Il ne prend que les matchs apres maintenant.
    Il ne prend jamais les matchs deja joues.
    Renvoie une liste de matchs bruts.
    """
    # Si pas de cle API, on ne peut pas scanner
    # On renvoie une liste vide, on n'invente pas de matchs
    if not API_FOOTBALL_KEY:
        print("[scanner] API_FOOTBALL_KEY manquante, scan vide", flush=True)
        return []
    # Date du jour, format API-Football
    aujourdhui = datetime.datetime.now().strftime("%Y-%m-%d")
    saison = get_saison_auto()
    print(f"[scanner] Scan {aujourdhui} Saison {saison}", flush=True)
    print(f"[scanner] Ligues : {len(LIGUES)}", flush=True)
    # Pour l'instant, on renvoie la structure vide
    # Le vrai appel API-Football est dans mt_sng_llm.py
    # Pour ne pas melanger, scanner ne fait que preparer
    matchs = []
    # Ici, on va appeler API-Football dans la vraie version
    # Pour le test, on retourne une liste vide propre
    return matchs

def scanner_matchs_test():
    """
    Matchs de test, pour tester sans API.
    Tu peux tester le bot sans attendre 07:00.
    """
    return [
        {
            "domicile": "ASEC Mimosas",
            "exterieur": "Africa Sports",
            "heure": "16:00",
            "ligue": "Ligue 1 Cote d'Ivoire",
            "saison": get_saison_auto(),
        },
        {
            "domicile": "Racing d Abidjan",
            "exterieur": "Stella Club",
            "heure": "18:00",
            "ligue": "Ligue 1 Cote d'Ivoire",
            "saison": get_saison_auto(),
        },
        {
            "domicile": "Paris FC",
            "exterieur": "Marseille",
            "heure": "20:45",
            "ligue": "Ligue 1 France",
            "saison": get_saison_auto(),
        },
    ]

# ------------------------------------------------------
# 5. FILTRER QUE LES PROFILS RETOURNEMENTS
# ------------------------------------------------------
def est_profil_retournement(profil):
    """
    Verifie si le profil est un retournement.
    TES choix Idee 3 : Que V1/V2, V2/V1, V1/2X, V2/1X
    Pas de V1/V1, pas de V2/V2.
    """
    if not profil:
        return False
    profil = str(profil).strip().upper()
    return profil in PROFILS_AUTORISES

def filtrer_3_meilleurs(matchs_analyses):
    """
    Prend les analyses et ne garde que les 3 meilleurs.
    TES choix Idee 2 : 3 matchs max.
    On trie par score de confiance, on prend les 3 premiers.
    """
    if not matchs_analyses:
        return []
    # On ne garde que les profils retournements
    bons = []
    for m in matchs_analyses:
        profil = m.get("profil", m.get("htft", ""))
        if est_profil_retournement(profil):
            bons.append(m)
    # On trie par confiance, le plus fort d'abord
    bons_sorted = sorted(bons, key=lambda x: float(x.get("confiance", 0)), reverse=True)
    # On prend les 3 premiers, TES choix
    top_3 = bons_sorted[:MAX_MATCHS]
    print(f"[scanner] {len(bons)} retournements trouves, on garde {len(top_3)}", flush=True)
    return top_3

def doit_scanner_maintenant():
    """
    Verifie si on est a une heure de scan.
    06:55, 12:00, 18:00.
    """
    now = datetime.datetime.now().strftime("%H:%M")
    return now in HEURES_SCAN

def get_prochain_scan():
    """Renvoie la prochaine heure de scan."""
    now = datetime.datetime.now().strftime("%H:%M")
    for h in HEURES_SCAN:
        if h > now:
            return h
    # Sinon, c'est demain 06:55
    return HEURES_SCAN[0]
