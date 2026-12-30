# mt_sng_apprentissage.py - MT-SNG - Le professeur, 22:00
import datetime
try:
    from zoneinfo import ZoneInfo
    FUSEAU_ABIDJAN = ZoneInfo("Africa/Abidjan")
except Exception:
    FUSEAU_ABIDJAN = None

DERNIERES = 30
SEUIL_ERREURS = 3

def _signe(score_dom, score_ext):
    if score_dom > score_ext:
        return "V1"
    if score_dom < score_ext:
        return "V2"
    return "X"

def profil_reel(res):
    """res = scanner.chercher_resultat() -> 'V1/V2', 'X/V1', etc. ou None."""
    if not res:
        return None
    if None in (res.get("mi_temps_domicile"), res.get("mi_temps_exterieur"),
                res.get("score_domicile"), res.get("score_exterieur")):
        return None
    ht = _signe(res["mi_temps_domicile"], res["mi_temps_exterieur"])
    ft = _signe(res["score_domicile"], res["score_exterieur"])
    return f"{ht}/{ft}"

def prediction_vraie(profil_predit, profil_vrai):
    if not profil_predit or not profil_vrai or "/" not in profil_predit:
        return False
    ht_p, ft_p = profil_predit.strip().upper().split("/", 1)
    ht_v, ft_v = profil_vrai.strip().upper().split("/", 1)
    if ht_p != ht_v:
        return False
    if ft_p == "2X":
        return ft_v in ("X", "V2")
    if ft_p == "1X":
        return ft_v in ("V1", "X")
    return ft_p == ft_v

def verifier_resultats_du_jour(vrais_resultats=None):
    """Sans argument : va chercher les scores tout seul sur ESPN."""
    from database import charger_memoire, sauvegarder_memoire, heure_abidjan_str
    memoire = charger_memoire()
    verifies = vrai = faux = attente = 0

    if vrais_resultats:
        a_verifier = vrais_resultats
    else:
        a_verifier = [p for p in memoire.get("predictions", [])
                      if p.get("resultat") in (None, "En attente")][-DERNIERES:]

    for p in a_verifier:
        domicile, exterieur = p.get("domicile", "-"), p.get("exterieur", "-")
        if vrais_resultats:
            vrai_profil = p.get("vrai_profil", p.get("profil", "-"))
            vrai_score = p.get("vrai_score", p.get("score", ""))
            cible = next((x for x in reversed(memoire["predictions"])
                          if x.get("domicile") == domicile and x.get("exterieur") == exterieur
                          and x.get("resultat") in (None, "En attente")), None)
        else:
            cible = p
            try:
                from scanner import chercher_resultat
                res = chercher_resultat(domicile, exterieur, str(p.get("date", ""))[:10])
            except Exception as e:
                print(f"[apprentissage] Scanner bug {domicile} vs {exterieur} : {e}", flush=True)
                res = None
            vrai_profil = profil_reel(res)
            if not vrai_profil:
                attente += 1
                continue
            vrai_score = (f"MT {res['mi_temps_domicile']}-{res['mi_temps_exterieur']} "
                          f"/ FT {res['score_domicile']}-{res['score_exterieur']}")
        if not cible:
            continue
        est_vrai = prediction_vraie(cible.get("profil", ""), vrai_profil)
        cible["resultat"] = "Vrai" if est_vrai else "Faux"
        cible["vrai_profil"] = vrai_profil
        cible["vrai_score"] = vrai_score
        cible["date_resultat"] = heure_abidjan_str()
        memoire.setdefault("resultats", []).append({
            "date": heure_abidjan_str(), "domicile": domicile, "exterieur": exterieur,
            "predit": cible.get("profil", "-"), "vrai": vrai_profil,
            "resultat": cible["resultat"], "raison": cible.get("raison", "-"),
            "niveau": cible.get("niveau", "-"), "pourcent": cible.get("pourcent", 0)})
        for equipe in (domicile, exterieur):
            stats_eq = memoire.setdefault("equipes_suivies", {}).setdefault(
                equipe, {"retournements": 0, "total_matchs": 0})
            stats_eq["total_matchs"] += 1
            if est_vrai:
                stats_eq["retournements"] += 1
        verifies += 1
        if est_vrai:
            vrai += 1
        else:
            faux += 1
        print(f"[apprentissage] {domicile} vs {exterieur} : predit {cible.get('profil')} "
              f"reel {vrai_profil} ({vrai_score}) = {cible['resultat']}", flush=True)

    predictions = memoire.get("predictions", [])
    total_vrai = sum(1 for x in predictions if x.get("resultat") == "Vrai")
    total_faux = sum(1 for x in predictions if x.get("resultat") == "Faux")
    decides = total_vrai + total_faux
    memoire["stats"] = {"total": decides, "vrai": total_vrai, "faux": total_faux,
                        "en_attente": sum(1 for x in predictions if x.get("resultat") in (None, "En attente")),
                        "reussite": round(total_vrai / decides * 100, 1) if decides else 0}
    sauvegarder_memoire(memoire)
    return {"verifies": verifies, "vrai": vrai, "faux": faux, "en_attente": attente}

def apprendre_par_raison(memoire):
    resultats = memoire.get("resultats", [])[-DERNIERES:]
    corrections, erreurs, totaux = [], {}, {}
    for r in resultats:
        raison = str(r.get("raison", "Fatigue"))[:40]
        totaux[raison] = totaux.get(raison, 0) + 1
        if r.get("resultat") == "Faux":
            erreurs[raison] = erreurs.get(raison, 0) + 1
    for raison, total in totaux.items():
        nb = erreurs.get(raison, 0)
        if total >= SEUIL_ERREURS and nb >= SEUIL_ERREURS:
            corrections.append(f"{raison} : trompe {nb} fois sur {total}, je baisse le poids")
        elif total >= SEUIL_ERREURS and nb == 0:
            corrections.append(f"{raison} : vrai {total} fois sur {total}, je monte le poids")
    return corrections

def apprendre_par_equipe(memoire):
    corrections = []
    for equipe, data in memoire.get("equipes_suivies", {}).items():
        ret, tot = int(data.get("retournements", 0)), int(data.get("total_matchs", 0))
        if tot < SEUIL_ERREURS:
            continue
        if ret == 0:
            corrections.append(f"{equipe} : 0 retournement sur {tot} matchs, confiance baisse")
        elif ret == tot:
            corrections.append(f"{equipe} : {ret} retournements sur {tot} matchs, a suivre de pres")
    return corrections

def apprendre(vrais_resultats=None):
    bilan = verifier_resultats_du_jour(vrais_resultats)
    from database import charger_memoire, sauvegarder_memoire, heure_abidjan_str
    memoire = charger_memoire()
    corrections = apprendre_par_raison(memoire) + apprendre_par_equipe(memoire)
    existantes = {c.get("description") if isinstance(c, dict) else str(c)
                  for c in memoire.get("corrections", [])}
    for texte in corrections:
        if texte not in existantes:
            memoire.setdefault("corrections", []).append(
                {"date": heure_abidjan_str(), "description": texte})
    sauvegarder_memoire(memoire)
    return {"corrections": corrections, "stats": memoire.get("stats", {}), "bilan": bilan}

def apprendre_22h_sync(vrais_resultats=None):
    try:
        res = apprendre(vrais_resultats)
        bilan, stats, corrections = res["bilan"], res["stats"], res["corrections"]
        lignes = [f"Apprentissage 22h termine.",
                  f"Verifies ce soir : {bilan['verifies']} ({bilan['vrai']} Vrai, {bilan['faux']} Faux)",
                  f"Encore en attente : {bilan['en_attente']}",
                  f"Total : {stats.get('total',0)} decides, reussite {stats.get('reussite',0)}%"]
        if corrections:
            lignes.append("Corrections :")
            lignes += [f"- {c}" for c in corrections]
        else:
            lignes.append("Aucune nouvelle correction ce soir.")
        return "\n".join(lignes)
    except Exception as e:
        return f"Erreur apprentissage 22h : {e}"

def apprendre_22h(vrais_resultats=None):
    return apprendre_22h_sync(vrais_resultats)

def apprendre_tous_les_resultats(vrais_resultats=None):
    return apprendre_22h_sync(vrais_resultats)
