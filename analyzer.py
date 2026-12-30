# analyzer.py - MT-SNG - 4 PROFILS SEULEMENT + INFOS RECHERCHE + MEMOIRE
# PROFILS : V1/2X, V2/1X, V1/V2, V2/V1

def _bonus_memoire(memoire, equipe):
    """Historique reel de l'equipe dans les retournements observes."""
    try:
        stats = (memoire or {}).get("equipes_suivies", {}).get(equipe, {})
        total = int(stats.get("total_matchs", 0))
        ret = int(stats.get("retournements", 0))
        if total < 3:
            return 0.0
        return max(-3.0, min(3.0, (ret / total - 0.3) * 6))
    except Exception:
        return 0.0

def analyser_un_match(A, B, infos=None, memoire=None):
    infos = infos or {}
    ligue = infos.get("ligue", "")
    v1, n_pct, v2 = 33.0, 34.0, 33.0
    v1 += 6.0  # avantage domicile
    raisons, a_infos = [], False

    if infos.get("buteur_domicile_present") is False:
        v1 -= 5; v2 += 3; a_infos = True; raisons.append(f"Buteur {A} absent")
    if infos.get("buteur_exterieur_present") is False:
        v2 -= 5; v1 += 3; a_infos = True; raisons.append(f"Buteur {B} absent")
    if infos.get("gardien_domicile_present") is False:
        v1 -= 4; v2 += 2; a_infos = True; raisons.append(f"Gardien {A} absent")
    if infos.get("gardien_exterieur_present") is False:
        v2 -= 4; v1 += 2; a_infos = True; raisons.append(f"Gardien {B} absent")
    if infos.get("fatigue_domicile") is True:
        v1 -= 6; v2 += 3; a_infos = True; raisons.append(f"{A} fatigue")
    if infos.get("fatigue_exterieur") is True:
        v2 -= 6; v1 += 3; a_infos = True; raisons.append(f"{B} fatigue")

    forme_A, forme_B = infos.get("forme_domicile"), infos.get("forme_exterieur")
    if isinstance(forme_A, (int, float)) and isinstance(forme_B, (int, float)):
        v1 += (forme_A - forme_B) * 3
        v2 += (forme_B - forme_A) * 3
        a_infos = True
        raisons.append(f"Forme {A} {forme_A}/5 vs {B} {forme_B}/5")

    bonus_A, bonus_B = _bonus_memoire(memoire, A), _bonus_memoire(memoire, B)
    if bonus_A or bonus_B:
        v1 += bonus_A; v2 += bonus_B; a_infos = True
        raisons.append(f"Memoire equipes {bonus_A:+.1f} / {bonus_B:+.1f}")

    if not a_infos:
        raisons.append("Sans info recherche, estimation prudente")

    if "Premier League" in ligue:
        v2 += 1.5; n_pct += 0.5
    if "La Liga" in ligue:
        v1 += 1.0; v2 += 0.5

    v1, n_pct, v2 = max(v1, 5.0), max(n_pct, 5.0), max(v2, 5.0)
    total = v1 + n_pct + v2
    v1 = round(v1 / total * 100, 1)
    n_pct = round(n_pct / total * 100, 1)
    v2 = round(100 - v1 - n_pct, 1)

    ecart = abs(v1 - v2)
    if v1 >= n_pct and v1 >= v2:
        profil = "V1/V2" if ecart < 6 else "V1/2X"
        raison_profil = "Domicile mene, Exterieur retourne en 2e MT" if ecart < 6 else "Domicile fort, Exterieur peut faire 2X"
        sur_choix = "V1"
    elif v2 >= v1 and v2 >= n_pct:
        profil = "V2/V1" if ecart < 6 else "V2/1X"
        raison_profil = "Exterieur mene, Domicile retourne en 2e MT" if ecart < 6 else "Exterieur fort, Domicile peut faire 1X"
        sur_choix = "V2"
    else:
        profil = "V1/V2" if v1 >= v2 else "V2/V1"
        raison_profil = "Match serre, retournement possible"
        sur_choix = "V1" if v1 >= v2 else "V2"

    # Indice de confiance, pas une probabilite du profil HT/FT.
    # Match serre + aucune info = indice bas, il peut passer sous le seuil 30.
    confiance = max(v1, v2)
    if ecart < 4:
        confiance -= 4
    if not a_infos:
        confiance -= 5
    confiance = round(max(15.0, min(55.0, confiance)), 1)

    return {
        "domicile": A, "exterieur": B, "ligue": ligue, "profil": profil,
        "raison": raison_profil + " | " + ", ".join(raisons),
        "pourcent": confiance, "score_final": confiance, "confiance": confiance,
        "pct_V1": v1, "pct_N": n_pct, "pct_V2": v2,
        "pct_strict": (v1, n_pct, v2), "mtfin_sur": profil,
        "sur_choix": sur_choix, "a_infos": a_infos, "rep70": "", "rep8": "",
    }
