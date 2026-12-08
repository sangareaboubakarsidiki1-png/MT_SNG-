# ======================================================
# scanner.py - MT-SNG - 260 lignes
# Role : Trouve les matchs tout seul, avec API-Football
# TES CHOIX :
# 1. Scan 06:55 + 12:00 + 18:00
# 2. Saison auto, pas besoin de refaire chaque saison
# 3. 3 matchs max par scan, que les profils retournements
# 4. Pas de Toggle, pas de database.py, simple
# CORRECTION 08/12 : Avant il retournait toujours [], il ne scannait rien
# Maintenant il appelle vraiment API-Football + Ligue des Champions
# ======================================================
# Sommaire :
# 1. Imports + Config
# 2. Saison auto
# 3. Ligues a suivre
# 4. Scanner les matchs du jour + semaine
# 5. Filtrer que les profils retournements
# ======================================================
import os
import datetime

# ------------------------------------------------------
# 1. CONFIG
# ------------------------------------------------------
API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY", "").strip()
HEURES_SCAN = ["06:55", "12:00", "18:00"]
MAX_MATCHS = 3
PROFILS_AUTORISES = ["V1/V2", "V2/V1", "V1/2X", "V2/1X"]

# ------------------------------------------------------
# 2. SAISON AUTO
# ------------------------------------------------------
def get_saison_auto():
    """Renvoie la saison en cours, tout seul."""
    now = datetime.datetime.now()
    annee = now.year
    mois = now.month
    if mois >= 8:
        return f"{annee}-{annee + 1}"
    else:
        return f"{annee - 1}-{annee}"

def get_saison_api():
    """Renvoie l'annee pour API-Football, ex : 2026."""
    saison = get_saison_auto()
    return int(saison.split("-")[0])

# ------------------------------------------------------
# 3. LIGUES A SUIVRE - VRAIS IDs API-FOOTBALL
# ------------------------------------------------------
# CORRECTION : Avant IDs 1,2,3,4,5 faux, maintenant vrais IDs API-Football
# 2 = Ligue des Champions, 3 = Europa League, 39 = Premier League, etc.
LIGUES = [
    {"id": 2, "nom": "Ligue des Champions", "pays": "Europe"},
    {"id": 3, "nom": "Europa League", "pays": "Europe"},
    {"id": 39, "nom": "Premier League", "pays": "Angleterre"},
    {"id": 140, "nom": "La Liga", "pays": "Espagne"},
    {"id": 135, "nom": "Serie A", "pays": "Italie"},
    {"id": 78, "nom": "Bundesliga", "pays": "Allemagne"},
    {"id": 61, "nom": "Ligue 1 France", "pays": "France"},
    {"id": 62, "nom": "Ligue 2 France", "pays": "France"},
    {"id": 40, "nom": "Championship Angleterre", "pays": "Angleterre"},
    {"id": 88, "nom": "Eredivisie Pays-Bas", "pays": "Pays-Bas"},
    {"id": 406, "nom": "Ligue 1 Cote d'Ivoire", "pays": "Cote d'Ivoire"},
]

def list_ligues():
    """Renvoie la liste des ligues."""
    return LIGUES

# ------------------------------------------------------
# 4. SCANNER LES MATCHS DU JOUR + SEMAINE
# ------------------------------------------------------
def appel_api_football(date_str, ligue_id, saison_annee):
    """Appelle API-Football pour une ligue, une date."""
    try:
        import requests
        url = "https://v3.football.api-sports.io/fixtures"
        headers = {"x-apisports-key": API_FOOTBALL_KEY}
        params = {"league": ligue_id, "season": saison_annee, "date": date_str}
        r = requests.get(url, headers=headers, params=params, timeout=20)
        if r.status_code != 200:
            print(f"[scanner] API erreur ligue {ligue_id} : {r.status_code}", flush=True)
            return []
        data = r.json()
        matchs = []
        for item in data.get("response", []):
            fixture = item.get("fixture", {})
            league = item.get("league", {})
            teams = item.get("teams", {})
            domicile = teams.get("home", {}).get("name", "-")
            exterieur = teams.get("away", {}).get("name", "-")
            if not domicile or not exterieur:
                continue
            matchs.append({
                "domicile": domicile,
                "exterieur": exterieur,
                "date": str(fixture.get("date", date_str))[:10],
                "heure": str(fixture.get("date", ""))[11:16],
                "ligue": league.get("name", ""),
                "ligue_id": ligue_id,
                "pays": league.get("country", ""),
                "saison": get_saison_auto(),
                "fixture_id": fixture.get("id", 0),
                "statut": fixture.get("status", {}).get("short", ""),
            })
        return matchs
    except Exception as e:
        print(f"[scanner] Erreur appel API ligue {ligue_id} : {e}", flush=True)
        return []

def scanner_matchs_du_jour():
    """Scanne les vrais matchs du jour, avec API-Football."""
    if not API_FOOTBALL_KEY:
        print("[scanner] API_FOOTBALL_KEY manquante, scan vide", flush=True)
        return []
    aujourdhui = datetime.datetime.now().strftime("%Y-%m-%d")
    saison_annee = get_saison_api()
    saison = get_saison_auto()
    print(f"[scanner] Scan {aujourdhui} Saison {saison}", flush=True)
    print(f"[scanner] Ligues : {len(LIGUES)}", flush=True)
    tous = []
    for ligue in LIGUES:
        matchs_ligue = appel_api_football(aujourdhui, ligue["id"], saison_annee)
        print(f"[scanner] {ligue['nom']} : {len(matchs_ligue)} matchs", flush=True)
        tous.extend(matchs_ligue)
    print(f"[scanner] Total matchs du jour : {len(tous)}", flush=True)
    return tous

def get_matchs_semaine():
    """Fonction appelee par le cerveau. Elle renvoie les matchs du jour + semaine.
    CORRECTION : Avant cette fonction n'existait pas, le cerveau recevait [].
    """
    # Pour l'instant on scanne le jour, c'est ce qui compte pour 07:00, 12:00, 18:00
    # On scanne aujourd'hui, et si 0 match, on essaie demain aussi
    matchs = scanner_matchs_du_jour()
    if matchs:
        return matchs
    # Si 0 match aujourd'hui, on essaie demain, pour ne pas rester a 0
    try:
        demain = (datetime.datetime.now() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        saison_annee = get_saison_api()
        tous_demain = []
        for ligue in LIGUES:
            tous_demain.extend(appel_api_football(demain, ligue["id"], saison_annee))
        print(f"[scanner] Demain {demain} : {len(tous_demain)} matchs", flush=True)
        return tous_demain
    except Exception as e:
        print(f"[scanner] Erreur scan demain : {e}", flush=True)
        return []

def scanner_matchs_test():
    """Matchs de test, pour tester sans API."""
    return [
        {"domicile": "ASEC Mimosas", "exterieur": "Africa Sports", "heure": "16:00", "ligue": "Ligue 1 Cote d'Ivoire", "saison": get_saison_auto()},
        {"domicile": "Racing d Abidjan", "exterieur": "Stella Club", "heure": "18:00", "ligue": "Ligue 1 Cote d'Ivoire", "saison": get_saison_auto()},
        {"domicile": "Paris FC", "exterieur": "Marseille", "heure": "20:45", "ligue": "Ligue 1 France", "saison": get_saison_auto()},
    ]

# ------------------------------------------------------
# 5. FILTRER QUE LES PROFILS RETOURNEMENTS
# ------------------------------------------------------
def est_profil_retournement(profil):
    """Verifie si le profil est un retournement."""
    if not profil:
        return False
    profil = str(profil).strip().upper()
    return profil in PROFILS_AUTORISES

def filtrer_3_meilleurs(matchs_analyses):
    """Prend les analyses et ne garde que les 3 meilleurs."""
    if not matchs_analyses:
        return []
    bons = []
    for m in matchs_analyses:
        profil = m.get("profil", m.get("htft", ""))
        if est_profil_retournement(profil):
            bons.append(m)
    bons_sorted = sorted(bons, key=lambda x: float(x.get("confiance", 0)), reverse=True)
    top_3 = bons_sorted[:MAX_MATCHS]
    print(f"[scanner] {len(bons)} retournements trouves, on garde {len(top_3)}", flush=True)
    return top_3

def doit_scanner_maintenant():
    """Verifie si on est a une heure de scan."""
    now = datetime.datetime.now().strftime("%H:%M")
    return now in HEURES_SCAN

def get_prochain_scan():
    """Renvoie la prochaine heure de scan."""
    now = datetime.datetime.now().strftime("%H:%M")
    for h in HEURES_SCAN:
        if h > now:
            return h
    return HEURES_SCAN[0]
