# mt_sng_cerveau.py - CERVEAU - VERSION 3 NIVEAUX
# 1. SUR Avec donnees - Clair, mise normale
# 2. PRUDENT Avec donnees - Match doute entre 2 opposes, mise / 2
# 3. PRUDENT Sans donnees - Pas de preuve, mise / 2, on ecrit Sans donnees
import os

def _est_doute(res, score):
    """Match doute = les 2 equipes sont proches, ou score 40-45% limite."""
    # Si score est 40-44%, c'est limite, c'est doute
    if 40 <= score <= 44:
        return True
    # Si le juge dit que c'est serre, on regarde la confiance
    # Dans analyzer, confiance proche de 50 = doute
    conf = float(res.get("confiance", 50))
    if 45 <= conf <= 55:
        return True
    return False

def generer_coupons_et_images(memoire=None, seuil_min=30):
    coupons = []
    images = []
    try:
        from scanner import scanner_matchs_du_jour
        matchs = scanner_matchs_du_jour()
        print(f"[cerveau] Scanner a trouve : {len(matchs)} matchs", flush=True)
        try:
            from analyzer import analyser_un_match as analyser_python
        except Exception:
            analyser_python = None
        for m in matchs[:12]:
            A = m.get("domicile", "")
            B = m.get("exterieur", "")
            ligue = m.get("ligue", "")
            donnees_ok = m.get("donnees_ok", False)
            source = m.get("source", "AUCUNE")
            if not A or not B:
                continue
            try:
                if analyser_python:
                    infos = {"ligue": ligue, "retournements": 0, "total_matchs": 0, "raison": "Forme"}
                    res = analyser_python(A, B, infos, memoire)
                else:
                    res = {"domicile": A, "exterieur": B, "profil": "V1/2X", "raison": "Forme", "pourcent": 35.0, "confiance": 50.0}
                pourcent = float(res.get("pourcent", res.get("score_final", 0)))
                res["domicile"] = A
                res["exterieur"] = B
                res["ligue"] = ligue
                res["source"] = source
                res["donnees_ok"] = donnees_ok
                res["score_final"] = pourcent
                # --- 3 NIVEAUX ---
                if not donnees_ok:
                    # 3. PRUDENT Sans donnees - On n'a pas de preuve, on force PRUDENT
                    if pourcent >= 30:
                        res["niveau"] = "PRUDENT"
                        res["niveau_detail"] = "PRUDENT - Sans données - Mise / 2 - Ne joue pas gros"
                        coupons.append(res)
                        print(f"[cerveau] GARDE PRUDENT SANS DONNEES : {A} vs {B} = {pourcent}% - Source {source}", flush=True)
                    else:
                        print(f"[cerveau] Jette Sans donnees : {A} vs {B} = {pourcent}% < 30%", flush=True)
                    continue
                # Avec donnees
                if pourcent >= 40:
                    doute = _est_doute(res, pourcent)
                    if doute:
                        # 2. PRUDENT Avec donnees - Match doute entre 2 opposes
                        res["niveau"] = "PRUDENT"
                        res["niveau_detail"] = "PRUDENT - Avec données - Match douté - Mise / 2"
                        coupons.append(res)
                        print(f"[cerveau] GARDE PRUDENT AVEC DONNEES (doute) : {A} vs {B} = {pourcent}%", flush=True)
                    else:
                        # 1. SUR Avec donnees - Clair
                        res["niveau"] = "SUR"
                        res["niveau_detail"] = "SUR - Avec données - Mise normale"
                        coupons.append(res)
                        print(f"[cerveau] GARDE SUR AVEC DONNEES : {A} vs {B} = {pourcent}%", flush=True)
                elif pourcent >= 30:
                    # 2. PRUDENT Avec donnees - 30-39%
                    res["niveau"] = "PRUDENT"
                    res["niveau_detail"] = "PRUDENT - Avec données - Mise / 2"
                    coupons.append(res)
                    print(f"[cerveau] GARDE PRUDENT AVEC DONNEES : {A} vs {B} = {pourcent}%", flush=True)
                else:
                    print(f"[cerveau] Jette : {A} vs {B} = {pourcent}% < 30%", flush=True)
            except Exception as e:
                print(f"[cerveau] Erreur match {A} vs {B} : {e}", flush=True)
                continue
        if coupons:
            try:
                from coupon import creer_images_pour_coupons
                images = creer_images_pour_coupons(coupons)
            except Exception as e:
                print(f"[cerveau] Erreur images : {e}", flush=True)
                images = [None] * len(coupons)
    except Exception as e:
        print(f"[cerveau] Erreur generer_coupons : {e}", flush=True)
    return coupons, images

def apprendre_22h():
    return apprendre_22h_sync()

def apprendre_22h_sync():
    try:
        from database import charger_memoire, sauvegarder_memoire
        memoire = charger_memoire()
        predictions = memoire.get("predictions", [])
        vrai = 0
        faux = 0
        for p in predictions:
            if p.get("resultat") == "Vrai":
                vrai += 1
            elif p.get("resultat") == "Faux":
                faux += 1
        total = len(predictions)
        reussite = round((vrai / total) * 100, 1) if total > 0 else 0
        memoire["stats"] = {"total": total, "vrai": vrai, "faux": faux, "reussite": reussite}
        sauvegarder_memoire(memoire)
        print(f"[cerveau] Apprentissage 22:00 OK - Total: {total} Vrai: {vrai} Faux: {faux}", flush=True)
        return f"Apprentissage termine. Total: {total}, Vrai: {vrai}, Faux: {faux}"
    except Exception as e:
        print(f"[cerveau] Erreur apprentissage : {e}", flush=True)
        return f"Erreur apprentissage : {e}"
