# scanner.py - MT-SNG - VERSION 24H FUTUR - PAS DE MATCHS DEJA JOUES
# REGLE : On ne prend que les matchs qui vont se jouer dans les 24h qui viennent.
# Si le match est deja joue, on le jette. Si le match est dans 3 jours, on le jette.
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

def heure_abidjan():
    if FUSEAU_ABIDJAN:
        return datetime.datetime.now(FUSEAU_ABIDJAN)
    return datetime.datetime.now()

# --- MATCHS AVEC HEURE - On met l'heure pour savoir si c'est deja joue ou dans 24h ---
# Format : (domicile, exterieur, ligue, championnat, date, heure_abidjan)
# Heure Abidjan = Heure GMT, Abidjan c'est GMT
MATCHS_AVEC_HEURE = [
    # 21 Dec 2026 - Dans les 24h a partir de 07:00 le 21 Dec
    ("Chelsea", "Aston Villa", "Premier League", "Angleterre - Premier League", "2026-12-21", "20:00"),
    ("Athletic Club", "Real Betis", "La Liga", "Espagne - La Liga", "2026-12-21", "20:00"),
    ("Rio Ave", "Benfica", "Primeira Liga", "Portugal - Primeira Liga", "2026-12-21", "18:45"),
    ("Famalicao", "FC Porto", "Primeira Liga", "Portugal - Primeira Liga", "2026-12-21", "20:45"),
    # 22 Dec 2026
    ("Universitatea Craiova", "Otelul Galati", "SuperLiga", "Roumanie - SuperLiga", "2026-12-22", "17:00"),
]

def scanner_matchs_du_jour():
    maintenant = heure_abidjan()
    date_jour = maintenant.strftime("%Y-%m-%d")
    print(f"[scanner] Scan {date_jour} {maintenant.strftime('%H:%M')} - Version 24h Futur", flush=True)
    matchs = []
    # 1. API-Football si cle - On prend aujourd'hui + demain = 24h
    api_key = os.getenv("API_FOOTBALL_KEY", "").strip()
    if api_key:
        try:
            import urllib.request, json
            # On cherche aujourd'hui ET demain, pour avoir les 24h
            demain = (maintenant + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
            for d in [date_jour, demain]:
                url = f"https://v3.football.api-sports.io/fixtures?date={d}"
                req = urllib.request.Request(url, headers={"x-apisports-key": api_key})
                with urllib.request.urlopen(req, timeout=15) as r:
                    resp = json.loads(r.read().decode("utf-8"))
                for item in resp.get("response", [])[:10]:
                    try:
                        # On verifie l'heure : si le match est deja joue, on jette
                        date_str = item["fixture"]["date"]  # Ex: 2026-12-21T20:00:00+00:00
                        # On convertit en heure Abidjan
                        dt = datetime.datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                        if FUSEAU_ABIDJAN:
                            dt_abidjan = dt.astimezone(FUSEAU_ABIDJAN).replace(tzinfo=None)
                        else:
                            dt_abidjan = dt.replace(tzinfo=None)
                        # REGLE 24H : Si le match est deja passe, on jette. Si il est dans plus de 24h, on jette.
                        diff_heures = (dt_abidjan - maintenant).total_seconds() / 3600
                        if diff_heures < 0:
                            print(f"[scanner] Jette passe : {item['teams']['home']['name']} vs {item['teams']['away']['name']} - deja joue il y a {abs(diff_heures):.1f}h", flush=True)
                            continue
                        if diff_heures > 24:
                            print(f"[scanner] Jette trop loin : {item['teams']['home']['name']} dans {diff_heures:.1f}h > 24h", flush=True)
                            continue
                        dom = item["teams"]["home"]["name"]
                        ext = item["teams"]["away"]["name"]
                        ligue = item["league"]["name"]
                        championnat = f"{item['league']['country']} - {ligue}"
                        matchs.append({"domicile": dom, "exterieur": ext, "ligue": ligue, "championnat": championnat, "date": d, "heure": dt_abidjan.strftime("%H:%M"), "source": "API-FOOTBALL", "donnees_ok": True, "texte_donnees": ""})
                    except Exception:
                        continue
            print(f"[scanner] API-Football 24h : {len(matchs)} matchs", flush=True)
            if matchs:
                return matchs[:4]  # 4 max, pas 8
        except Exception as e:
            print(f"[scanner] API-Football erreur : {e}", flush=True)
    # 2. Secours par DATE + HEURE - On ne prend que les 24h futures
    print(f"[scanner] Secours 24h pour {date_jour}", flush=True)
    for dom, ext, ligue, championnat, date_match, heure_match in MATCHS_AVEC_HEURE:
        try:
            dt_match = datetime.datetime.strptime(f"{date_match} {heure_match}", "%Y-%m-%d %H:%M")
            diff_heures = (dt_match - maintenant).total_seconds() / 3600
            # REGLE 24H : Pas de passe, pas de trop loin
            if diff_heures < 0:
                print(f"[scanner] Jette passe : {dom} vs {ext} - deja joue", flush=True)
                continue
            if diff_heures > 24:
                print(f"[scanner] Jette trop loin : {dom} vs {ext} dans {diff_heures:.1f}h", flush=True)
                continue
            matchs.append({"domicile": dom, "exterieur": ext, "ligue": ligue, "championnat": championnat, "date": date_match, "heure": heure_match, "source": "AUCUNE", "donnees_ok": False, "texte_donnees": ""})
            print(f"[scanner] Garde 24h : {dom} vs {ext} - {championnat} - Dans {diff_heures:.1f}h - {heure_match} Abidjan", flush=True)
        except Exception as e:
            print(f"[scanner] Erreur {dom} : {e}", flush=True)
    if not matchs:
        print(f"[scanner] Aucun match dans les 24h pour {date_jour}", flush=True)
    return matchs[:4]
