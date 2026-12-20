# scanner.py - MT-SNG - VERSION RAPIDE - 30 secondes max
# On ne fait plus 4 appels par match. On fait 1 seul appel par match.
import os
import datetime

try:
    from zoneinfo import ZoneInfo
    FUSEAU_ABIDJAN = ZoneInfo("Africa/Abidjan")
except Exception:
    FUSEAU_ABIDJAN = None

def date_abidjan():
    if FUSEAU_ABIDJAN:
        return datetime.datetime.now(FUSEAU_ABIDJAN).strftime("%Y-%m-%d")
    return datetime.date.today().strftime("%Y-%m-%d")

def scanner_matchs_du_jour():
    date_jour = date_abidjan()
    print(f"[scanner] Scan {date_jour} - Version rapide", flush=True)
    matchs = []
    # 1. API-Football si cle - 1 appel, rapide
    api_key = os.getenv("API_FOOTBALL_KEY", "").strip()
    if api_key:
        try:
            import urllib.request, json
            url = f"https://v3.football.api-sports.io/fixtures?date={date_jour}"
            req = urllib.request.Request(url, headers={"x-apisports-key": api_key})
            with urllib.request.urlopen(req, timeout=15) as r:
                resp = json.loads(r.read().decode("utf-8"))
            for item in resp.get("response", [])[:12]:
                try:
                    dom = item["teams"]["home"]["name"]
                    ext = item["teams"]["away"]["name"]
                    ligue = item["league"]["name"]
                    matchs.append({"domicile": dom, "exterieur": ext, "ligue": ligue, "source": "API-FOOTBALL", "donnees_ok": True, "texte_donnees": ""})
                except Exception:
                    continue
            print(f"[scanner] API-Football : {len(matchs)} matchs", flush=True)
            if matchs:
                return matchs
        except Exception as e:
            print(f"[scanner] API-Football erreur : {e}", flush=True)
    # 2. Secours rapide - On ne teste pas Tavily / RSS pour chaque match, on renvoie les matchs de tes ligues
    # Le cerveau va calculer avec Python, meme sans Tavily, et il va marquer PRUDENT Sans donnees
    # C'est rapide, 0 seconde, pas 5 minutes
    print("[scanner] API-Football = 0, secours rapide - Sans donnees, mais on envoie quand meme", flush=True)
    matchs = [
        {"domicile": "Arsenal", "exterieur": "Manchester United", "ligue": "Premier League", "source": "AUCUNE", "donnees_ok": False, "texte_donnees": ""},
        {"domicile": "Atalanta", "exterieur": "Napoli", "ligue": "Serie A", "source": "AUCUNE", "donnees_ok": False, "texte_donnees": ""},
        {"domicile": "Celta Vigo", "exterieur": "Atletico Madrid", "ligue": "La Liga", "source": "AUCUNE", "donnees_ok": False, "texte_donnees": ""},
        {"domicile": "Freiburg", "exterieur": "Stuttgart", "ligue": "Bundesliga", "source": "AUCUNE", "donnees_ok": False, "texte_donnees": ""},
        {"domicile": "Feyenoord", "exterieur": "Twente", "ligue": "Eredivisie", "source": "AUCUNE", "donnees_ok": False, "texte_donnees": ""},
        {"domicile": "PSV Eindhoven", "exterieur": "PEC Zwolle", "ligue": "Eredivisie", "source": "AUCUNE", "donnees_ok": False, "texte_donnees": ""},
        {"domicile": "Stade d'Abidjan", "exterieur": "AFAD", "ligue": "Ligue 1 Cote d'Ivoire", "source": "AUCUNE", "donnees_ok": False, "texte_donnees": ""},
        {"domicile": "San Pedro", "exterieur": "Korhogo", "ligue": "Ligue 1 Cote d'Ivoire", "source": "AUCUNE", "donnees_ok": False, "texte_donnees": ""},
    ]
    return matchs
