# analyzer.py - MT-SNG - 4 PROFILS SEULEMENT + INFOS RECHERCHE
# PROFILS AUTORISES : V1/2X, V2/1X, V1/V2, V2/V1
# INTERDIT : V1/V1, V2/V2, X/X
import hashlib

def _hash_score(nom):
    h = hashlib.md5(nom.encode("utf-8")).hexdigest()
    return int(h[:2], 16) % 10

def analyser_un_match(A, B, infos=None, memoire=None):
    infos = infos or {}
    ligue = infos.get("ligue", "")
    v1, n_pct, v2 = 33.0, 34.0, 33.0
    v1 += 7.0  # Domicile
    raisons = []

    # --- INFOS ESSENTIELLES VENUES DE recherche.py ---
    a_infos = False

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

    # Forme si un jour on l'extrait (0 a 5)
    forme_A, forme_B = infos.get("forme_domicile"), infos.get("forme_exterieur")
    if isinstance(forme_A, (int, float)) and isinstance(forme_B, (int, float)):
        v1 += (forme_A - forme_B) * 3
        v2 += (forme_B - forme_A) * 3
        a_infos = True; raisons.append(f"Forme {A} {forme_A}/5 vs {B} {forme_B}/5")

    # Secours seulement si recherche n'a rien trouve
    if not a_infos:
        force_A, force_B = _hash_score(A), _hash_score(B)
        v1 += (force_A - 4) * 0.6
        v2 += (force_B - 4) * 0.6
        n_pct += (4 - abs(force_A - force_B)) * 0.5
        raisons.append("Sans info recherche, estimation prudente")

    if "Premier League" in ligue:
        v2 += 2.0; n_pct += 1.0
    if "La Liga" in ligue:
        v1 += 1.0; v2 += 1.0

    total = v1 + n_pct + v2
    v1 = round(v1 / total * 100, 1)
    n_pct = round(n_pct / total * 100, 1)
    v2 = round(v2 / total * 100, 1)
    confiance = max(v1, n_pct, v2)

    # --- 4 PROFILS SEULEMENT ---
    ecart = abs(v1 - v2)
    if v1 >= n_pct and v1 >= v2:
        profil = "V1/V2" if ecart < 6 else "V1/2X"
        raison_profil = "Domicile mène, Extérieur retourne en 2e MT" if ecart < 6 else "Domicile fort, Extérieur peut faire 2X"
        sur_choix = "V1"
    elif v2 >= v1 and v2 >= n_pct:
        profil = "V2/V1" if ecart < 6 else "V2/1X"
        raison_profil = "Extérieur mène, Domicile retourne en 2e MT" if ecart < 6 else "Extérieur fort, Domicile peut faire 1X"
        sur_choix = "V2"
    else:
        profil = "V1/V2" if v1 >= v2 else "V2/V1"
        raison_profil = "Match nul probable, mais retournement probable"
        sur_choix = "V1" if v1 >= v2 else "V2"

    raison = raison_profil + " | " + ", ".join(raisons)

    return {
        "domicile": A, "exterieur": B, "ligue": ligue,
        "profil": profil, "raison": raison,
        "pourcent": confiance, "score_final": confiance, "confiance": confiance,
        "pct_V1": v1, "pct_N": n_pct, "pct_V2": v2,
        "pct_strict": (v1, n_pct, v2),
        "mtfin_sur": profil, "sur_choix": sur_choix,
        "rep70": "", "rep8": "",
    }
