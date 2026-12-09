# ======================================================
# scanner.py - MT-SNG - CORRECTION 09/12
# Role : Trouve les matchs tout seul
# CORRECTION : Avant si API-Football = 0, on restait a 0
# Maintenant si API-Football = 0, on passe sur Tavily
# Comme SNG BET bot qui a trouve Viking vs Feyenoord avec TAVILY_AUTO
# ======================================================
import os
import datetime

API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY", "").strip()
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "").strip()
HEURES_SCAN = ["06:55", "12:00", "18:00"]
MAX_MATCHS = 3
PROFILS_AUTORISES = ["V1/V2", "V2/V1", "V1/2X", "V2/1X"]

def get_saison_auto():
    now = datetime.datetime.now()
    annee = now.year
    mois = now.month
    if mois >= 8:
        return f"{annee}-{annee + 1}"
    else:
        return f"{annee - 1}-{annee}"

def get_saison_api():
    saison = get_saison_auto()
    return int(saison.split("-")[0])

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
    return LIGUES

# ------------------------------------------------------
# 1. API-FOOTBALL - Comme avant
# ------------------------------------------------------
def appel_api_football(date_str, ligue_id, saison_annee):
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
                "source": "API_FOOTBALL",
            })
        return matchs
    except Exception as e:
        print(f"[scanner] Erreur appel API ligue {ligue_id} : {e}", flush=True)
        return []

# ------------------------------------------------------
# 2. NOUVEAU - TAVILY FALLBACK - Comme SNG BET bot
# ------------------------------------------------------
def get_matchs_via_tavily(date_str):
    """Si API-Football = 0, on demande a Tavily : Quels matchs de Ligue des Champions aujourd'hui ?"""
    if not TAVILY_API_KEY:
        print("[scanner] TAVILY_API_KEY manquante, pas de fallback", flush=True)
        return []
    try:
        import requests
        import re
        print(f"[scanner] Fallback Tavily pour {date_str}", flush=True)
        url = "https://api.tavily.com/search"
        headers = {"Content-Type": "application/json"}
        payload = {
            "api_key": TAVILY_API_KEY,
            "query": f"UEFA Champions League fixtures {date_str} matches today",
            "search_depth": "advanced",
            "max_results": 10,
            "include_answer": True,
        }
        r = requests.post(url, json=payload, headers=headers, timeout=30)
        if r.status_code != 200:
            print(f"[scanner] Tavily erreur : {r.status_code}", flush=True)
            return []
        data = r.json()
        texte = str(data.get("answer", "")) + " " + str(data.get("results", ""))
        # On cherche des patterns "Equipe vs Equipe"
        matchs = []
        # On cherche dans les resultats les titres qui ont "vs"
        for res in data.get("results", []):
            titre = res.get("title", "") + " " + res.get("content", "")
            # Ex : "Viking vs Feyenoord", "Real Madrid vs Man City"
            trouves = re.findall(r"([A-Z][A-Za-z ]{2,30})\s+vs\s+([A-Z][A-Za-z ]{2,30})", titre)
            for dom, ext in trouves:
                dom = dom.strip()
                ext = ext.strip()
                # On evite les doublons et les faux
                if len(dom) < 3 or len(ext) < 3:
                    continue
                if any(m["domicile"] == dom and m["exterieur"] == ext for m in matchs):
                    continue
                matchs.append({
                    "domicile": dom,
                    "exterieur": ext,
                    "date": date_str,
                    "heure": "20:00",
                    "ligue": "Ligue des Champions",
                    "ligue_id": 2,
                    "pays": "Europe",
                    "saison": get_saison_auto(),
                    "fixture_id": 0,
                    "statut": "NS",
                    "source": "TAVILY_AUTO",
                })
        print(f"[scanner] Tavily a trouve : {len(matchs)} matchs", flush=True)
        return matchs
    except Exception as e:
        print(f"[scanner] Erreur Tavily : {e}", flush=True)
        return []

def scanner_matchs_du_jour():
    if not API_FOOTBALL_KEY and not TAVILY_API_KEY:
        print("[scanner] Aucune cle API, scan vide", flush=True)
        return []
    aujourdhui = datetime.datetime.now().strftime("%Y-%m-%d")
    saison_annee = get_saison_api()
    saison = get_saison_auto()
    print(f"[scanner] Scan {aujourdhui} Saison {saison}", flush=True)
    tous = []
    # Etape 1 - API-Football
    if API_FOOTBALL_KEY:
        for ligue in LIGUES:
            matchs_ligue = appel_api_football(aujourdhui, ligue["id"], saison_annee)
            print(f"[scanner] {ligue['nom']} : {len(matchs_ligue)} matchs", flush=True)
            tous.extend(matchs_ligue)
    print(f"[scanner] Total API-Football : {len(tous)}", flush=True)
    # Etape 2 - Si 0, on passe sur Tavily, comme SNG BET bot
    if not tous:
        print("[scanner] API-Football = 0, on passe sur Tavily", flush=True)
        tous = get_matchs_via_tavily(aujourdhui)
    print(f"[scanner] Total matchs du jour : {len(tous)}", flush=True)
    return tous

def get_matchs_semaine():
    matchs = scanner_matchs_du_jour()
    if matchs:
        return matchs
    try:
        demain = (datetime.datetime.now() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        print(f"[scanner] Essai demain {demain} avec Tavily", flush=True)
        return get_matchs_via_tavily(demain)
    except Exception as e:
        print(f"[scanner] Erreur scan demain : {e}", flush=True)
        return []

def scanner_matchs_test():
    return [
        {"domicile": "ASEC Mimosas", "exterieur": "Africa Sports", "heure": "16:00", "ligue": "Ligue 1 Cote d'Ivoire", "saison": get_saison_auto()},
        {"domicile": "Paris FC", "exterieur": "Marseille", "heure": "20:45", "ligue": "Ligue 1 France", "saison": get_saison_auto()},
    ]

def est_profil_retournement(profil):
    if not profil:
        return False
    profil = str(profil).strip().upper()
    return profil in PROFILS_AUTORISES

def filtrer_3_meilleurs(matchs_analyses):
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
    now = datetime.datetime.now().strftime("%H:%M")
    return now in HEURES_SCAN

def get_prochain_scan():
    now = datetime.datetime.now().strftime("%H:%M")
    for h in HEURES_SCAN:
        if h > now:
            return h
    return HEURES_SCAN[0]
