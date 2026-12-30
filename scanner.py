# scanner.py - MT-SNG - ESPN gratuit sans cle + API-Football si cle
import os, datetime, urllib.request, json
try:
    from zoneinfo import ZoneInfo
    FUSEAU_ABIDJAN = ZoneInfo("Africa/Abidjan")
except Exception:
    FUSEAU_ABIDJAN = None

def _maintenant_naive():
    if FUSEAU_ABIDJAN:
        return datetime.datetime.now(FUSEAU_ABIDJAN).replace(tzinfo=None)
    return datetime.datetime.now()

LIGUES_ESPN = [
    ("eng.1", "Premier League", "Angleterre - Premier League"),
    ("esp.1", "La Liga", "Espagne - La Liga"),
    ("ita.1", "Serie A", "Italie - Serie A"),
    ("ger.1", "Bundesliga", "Allemagne - Bundesliga"),
    ("fra.1", "Ligue 1", "France - Ligue 1"),
    ("ned.1", "Eredivisie", "Pays-Bas - Eredivisie"),
    ("por.1", "Primeira Liga", "Portugal - Primeira Liga"),
    ("eng.2", "Championship", "Angleterre - Championship"),
    ("esp.2", "La Liga 2", "Espagne - La Liga 2"),
    ("ita.2", "Serie B", "Italie - Serie B"),
    ("ger.2", "2. Bundesliga", "Allemagne - 2. Bundesliga"),
    ("fra.2", "Ligue 2", "France - Ligue 2"),
    ("uefa.champions", "Champions League", "Europe - Champions League"),
    ("uefa.europa", "Europa League", "Europe - Europa League"),
    ("uefa.europa.conf", "Conference League", "Europe - Conference League"),
]

def _espn_events(date_aaaammjj):
    for ligue_code, ligue_nom, championnat in LIGUES_ESPN:
        try:
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{ligue_code}/scoreboard?dates={date_aaaammjj}"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as r:
                resp = json.loads(r.read().decode("utf-8"))
            for ev in resp.get("events", []):
                yield ev, ligue_nom, championnat
        except Exception as e:
            print(f"[scanner] ESPN erreur {ligue_code} {date_aaaammjj} : {e}", flush=True)

def _parse_event(ev):
    dt = datetime.datetime.fromisoformat(ev.get("date", "").replace("Z", "+00:00"))
    dt_abidjan = dt.astimezone(FUSEAU_ABIDJAN).replace(tzinfo=None) if FUSEAU_ABIDJAN else dt.replace(tzinfo=None)
    comp = ev.get("competitions", [{}])[0]
    dom = ext = ""
    score_dom = score_ext = None
    mi_dom = mi_ext = None
    for c in comp.get("competitors", []):
        nom = c.get("team", {}).get("displayName", "")
        try:
            score = int(c.get("score")) if c.get("score") is not None else None
        except Exception:
            score = None
        lignes = c.get("linescores", []) or []
        try:
            mi = int(lignes[0].get("value")) if lignes else None
        except Exception:
            mi = None
        if c.get("homeAway") == "home":
            dom, score_dom, mi_dom = nom, score, mi
        if c.get("homeAway") == "away":
            ext, score_ext, mi_ext = nom, score, mi
    statut = ev.get("status", {}).get("type", {})
    return {"dt": dt_abidjan, "domicile": dom, "exterieur": ext,
            "score_domicile": score_dom, "score_exterieur": score_ext,
            "mi_temps_domicile": mi_dom, "mi_temps_exterieur": mi_ext,
            "termine": bool(statut.get("completed")), "etat": statut.get("state", "")}

def _espn_matchs(maintenant):
    matchs = []
    for delta in (0, 1):
        d = (maintenant + datetime.timedelta(days=delta)).strftime("%Y%m%d")
        for ev, ligue_nom, championnat in _espn_events(d):
            try:
                p = _parse_event(ev)
                diff = (p["dt"] - maintenant).total_seconds() / 3600
                if diff < 0 or diff > 24 or not p["domicile"] or not p["exterieur"]:
                    continue
                matchs.append({"domicile": p["domicile"], "exterieur": p["exterieur"],
                               "ligue": ligue_nom, "championnat": championnat,
                               "date": p["dt"].strftime("%Y-%m-%d"), "heure": p["dt"].strftime("%H:%M"),
                               "source": "ESPN", "donnees_ok": True, "texte_donnees": ""})
            except Exception:
                continue
    return matchs

def chercher_resultat(domicile, exterieur, date_str=""):
    """Pour apprendre_22h : score mi-temps + final, ou None si pas fini/introuvable."""
    dates = []
    try:
        base = datetime.datetime.strptime(date_str, "%Y-%m-%d") if date_str else _maintenant_naive()
    except Exception:
        base = _maintenant_naive()
    for delta in (-1, 0, 1):
        dates.append((base + datetime.timedelta(days=delta)).strftime("%Y%m%d"))
    def norm(s):
        return "".join(ch for ch in str(s).lower() if ch.isalnum())
    for d in dates:
        for ev, ligue_nom, championnat in _espn_events(d):
            try:
                p = _parse_event(ev)
                if norm(p["domicile"]) == norm(domicile) and norm(p["exterieur"]) == norm(exterieur):
                    if not p["termine"]:
                        return None
                    return p
            except Exception:
                continue
    return None

def scanner_matchs_du_jour():
    maintenant = _maintenant_naive()
    print(f"[scanner] Scan {maintenant.strftime('%Y-%m-%d %H:%M')} Abidjan", flush=True)
    api_key = os.getenv("API_FOOTBALL_KEY", "").strip()
    if api_key:
        try:
            matchs = []
            for delta in (0, 1):
                d = (maintenant + datetime.timedelta(days=delta)).strftime("%Y-%m-%d")
                url = f"https://v3.football.api-sports.io/fixtures?date={d}"
                req = urllib.request.Request(url, headers={"x-apisports-key": api_key})
                with urllib.request.urlopen(req, timeout=15) as r:
                    resp = json.loads(r.read().decode("utf-8"))
                for item in resp.get("response", []):
                    try:
                        dt = datetime.datetime.fromisoformat(item["fixture"]["date"].replace("Z", "+00:00"))
                        dt_abidjan = dt.astimezone(FUSEAU_ABIDJAN).replace(tzinfo=None) if FUSEAU_ABIDJAN else dt.replace(tzinfo=None)
                        diff = (dt_abidjan - maintenant).total_seconds() / 3600
                        if diff < 0 or diff > 24:
                            continue
                        ligue = item["league"]["name"]
                        matchs.append({"domicile": item["teams"]["home"]["name"],
                                       "exterieur": item["teams"]["away"]["name"], "ligue": ligue,
                                       "championnat": f"{item['league']['country']} - {ligue}",
                                       "date": dt_abidjan.strftime("%Y-%m-%d"),
                                       "heure": dt_abidjan.strftime("%H:%M"),
                                       "source": "API-FOOTBALL", "donnees_ok": True, "texte_donnees": ""})
                    except Exception:
                        continue
            if matchs:
                matchs.sort(key=lambda m: (m["date"], m["heure"]))
                print(f"[scanner] API-Football 24h : {len(matchs)} matchs", flush=True)
                return matchs[:20]
        except Exception as e:
            print(f"[scanner] API-Football erreur : {e}", flush=True)
    matchs = _espn_matchs(maintenant)
    vus, uniques = set(), []
    for m in matchs:
        cle = f"{m['domicile']}-{m['exterieur']}-{m['date']}"
        if cle not in vus:
            vus.add(cle)
            uniques.append(m)
    uniques.sort(key=lambda m: (m["date"], m["heure"]))
    print(f"[scanner] ESPN 24h : {len(uniques)} matchs", flush=True)
    return uniques[:20]
