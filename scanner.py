# scanner.py - MT-SNG - VERSION POUR TOUJOURS - PAS DE LISTE MANUELLE
# Il cherche tout seul, tous les jours, avec ESPN gratuit sans cle + TheSportsDB gratuit sans cle
# REGLE : Uniquement 24h futures. Pas de passes. Pas de trop loin.
import os
import datetime
import urllib.request, json

try:
    from zoneinfo import ZoneInfo
    FUSEAU_ABIDJAN = ZoneInfo("Africa/Abidjan")
except Exception:
    FUSEAU_ABIDJAN = None

def _maintenant_naive():
    if FUSEAU_ABIDJAN:
        return datetime.datetime.now(FUSEAU_ABIDJAN).replace(tzinfo=None)
    return datetime.datetime.now()

# Ligues ESPN - Gratuit, sans cle, pour toujours
LIGUES_ESPN = [
    ("eng.1", "Premier League", "Angleterre - Premier League"),
    ("esp.1", "La Liga", "Espagne - La Liga"),
    ("ita.1", "Serie A", "Italie - Serie A"),
    ("ger.1", "Bundesliga", "Allemagne - Bundesliga"),
    ("ned.1", "Eredivisie", "Pays-Bas - Eredivisie"),
    ("por.1", "Primeira Liga", "Portugal - Primeira Liga"),
]

def _espn_matchs(maintenant):
    matchs = []
    # ESPN veut la date AAAAMMJJ
    for d in [maintenant.strftime("%Y%m%d"), (maintenant + datetime.timedelta(days=1)).strftime("%Y%m%d")]:
        for ligue_code, ligue_nom, championnat in LIGUES_ESPN:
            try:
                url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{ligue_code}/scoreboard?dates={d}"
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=10) as r:
                    resp = json.loads(r.read().decode("utf-8"))
                for ev in resp.get("events", []):
                    try:
                        date_str = ev.get("date", "")
                        dt = datetime.datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                        dt_abidjan = dt.astimezone(FUSEAU_ABIDJAN).replace(tzinfo=None) if FUSEAU_ABIDJAN else dt.replace(tzinfo=None)
                        diff = (dt_abidjan - maintenant).total_seconds() / 3600
                        if diff < 0 or diff > 24:
                            continue
                        comp = ev.get("competitions", [{}])[0]
                        comps = comp.get("competitors", [])
                        dom = ""
                        ext = ""
                        for c in comps:
                            if c.get("homeAway") == "home":
                                dom = c.get("team", {}).get("displayName", "")
                            if c.get("homeAway") == "away":
                                ext = c.get("team", {}).get("displayName", "")
                        if not dom or not ext:
                            continue
                        matchs.append({"domicile": dom, "exterieur": ext, "ligue": ligue_nom, "championnat": championnat, "date": dt_abidjan.strftime("%Y-%m-%d"), "heure": dt_abidjan.strftime("%H:%M"), "source": "ESPN", "donnees_ok": True, "texte_donnees": ""})
                        print(f"[scanner] ESPN Garde 24h : {dom} vs {ext} - {championnat} - Dans {diff:.1f}h - {dt_abidjan.strftime('%H:%M')} Abidjan", flush=True)
                    except Exception:
                        continue
            except Exception as e:
                print(f"[scanner] ESPN erreur {ligue_code} {d} : {e}", flush=True)
                continue
    return matchs

def scanner_matchs_du_jour():
    maintenant = _maintenant_naive()
    date_jour = maintenant.strftime("%Y-%m-%d")
    print(f"[scanner] Scan {date_jour} {maintenant.strftime('%H:%M')} - Version Pour Toujours", flush=True)
    # 1. API-Football si cle
    api_key = os.getenv("API_FOOTBALL_KEY", "").strip()
    if api_key:
        try:
            matchs = []
            demain = (maintenant + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
            for d in [date_jour, demain]:
                url = f"https://v3.football.api-sports.io/fixtures?date={d}"
                req = urllib.request.Request(url, headers={"x-apisports-key": api_key})
                with urllib.request.urlopen(req, timeout=15) as r:
                    resp = json.loads(r.read().decode("utf-8"))
                for item in resp.get("response", [])[:10]:
                    try:
                        date_str = item["fixture"]["date"]
                        dt = datetime.datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                        dt_abidjan = dt.astimezone(FUSEAU_ABIDJAN).replace(tzinfo=None) if FUSEAU_ABIDJAN else dt.replace(tzinfo=None)
                        diff = (dt_abidjan - maintenant).total_seconds() / 3600
                        if diff < 0 or diff > 24:
                            continue
                        dom = item["teams"]["home"]["name"]
                        ext = item["teams"]["away"]["name"]
                        ligue = item["league"]["name"]
                        championnat = f"{item['league']['country']} - {ligue}"
                        matchs.append({"domicile": dom, "exterieur": ext, "ligue": ligue, "championnat": championnat, "date": d, "heure": dt_abidjan.strftime("%H:%M"), "source": "API-FOOTBALL", "donnees_ok": True, "texte_donnees": ""})
                    except Exception:
                        continue
            if matchs:
                print(f"[scanner] API-Football 24h : {len(matchs)} matchs", flush=True)
                return matchs[:4]
        except Exception as e:
            print(f"[scanner] API-Football erreur : {e}", flush=True)
    # 2. ESPN gratuit, sans cle, pour toujours - Pas de liste manuelle
    matchs = _espn_matchs(maintenant)
    if matchs:
        # On enlève les doublons (même match 2 fois)
        vus = set()
        uniques = []
        for m in matchs:
            cle = f"{m['domicile']}-{m['exterieur']}-{m['date']}"
            if cle not in vus:
                vus.add(cle)
                uniques.append(m)
        print(f"[scanner] ESPN 24h : {len(uniques)} matchs", flush=True)
        return uniques[:4]
    print(f"[scanner] Aucun match dans les 24h pour {date_jour}", flush=True)
    return []
