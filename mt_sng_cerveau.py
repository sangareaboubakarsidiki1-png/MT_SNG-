# mt_sng_cerveau.py - CERVEAU - VERSION 24H + LIGUE SUR COUPON
# REGLE : 1 ou 2 coupons max, pas 8. Ligue + Championnat sur le coupon.
import os

def _est_doute(res, score):
    if 40 <= score <= 44:
        return True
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
        print(f"[cerveau] Scanner 24h a trouve : {len(matchs)} matchs", flush=True)
        try:
            from analyzer import analyser_un_match as analyser_python
        except Exception:
            analyser_python = None
        # On trie pour garder les 2 meilleurs, pas 8
        resultats = []
        for m in matchs[:4]:
            A = m.get("domicile", "")
            B = m.get("exterieur", "")
            ligue = m.get("ligue", "")
            championnat = m.get("championnat", ligue)  # Ex: Angleterre - Premier League
            date_match = m.get("date", "")
            heure_match = m.get("heure", "")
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
                res["championnat"] = championnat  # <-- NOUVEAU : On met le championnat sur le coupon
                res["date"] = date_match
                res["heure"] = heure_match
                res["source"] = source
                res["donnees_ok"] = donnees_ok
                res["score_final"] = pourcent
                # --- 3 NIVEAUX ---
                if not donnees_ok:
                    if pourcent >= 30:
                        res["niveau"] = "PRUDENT"
                        res["niveau_detail"] = "PRUDENT - Sans données - Mise / 2 - Ne joue pas gros"
                        resultats.append(res)
                        print(f"[cerveau] PRUDENT SANS DONNEES : {A} vs {B} - {championnat} - {pourcent}%", flush=True)
                    continue
                if pourcent >= 40:
                    doute = _est_doute(res, pourcent)
                    if doute:
                        res["niveau"] = "PRUDENT"
                        res["niveau_detail"] = "PRUDENT - Avec données - Match douté - Mise / 2"
                        resultats.append(res)
                    else:
                        res["niveau"] = "SUR"
                        res["niveau_detail"] = "SUR - Avec données - Mise normale"
                        resultats.append(res)
                elif pourcent >= 30:
                    res["niveau"] = "PRUDENT"
                    res["niveau_detail"] = "PRUDENT - Avec données - Mise / 2"
                    resultats.append(res)
            except Exception as e:
                print(f"[cerveau] Erreur match {A} vs {B} : {e}", flush=True)
                continue
        # On garde les 2 meilleurs scores, pas 8
        resultats = sorted(resultats, key=lambda x: x.get("score_final", 0), reverse=True)[:2]
        coupons = resultats
        print(f"[cerveau] Coupons finaux : {len(coupons)} / 2 max", flush=True)
        for c in coupons:
            print(f"[cerveau] Coupon : {c['domicile']} vs {c['exterieur']} - {c.get('championnat')} - {c['heure']} Abidjan - {c['score_final']}% - {c['niveau']}", flush=True)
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
        return f"Apprentissage termine. Total: {total}, Vrai: {vrai}, Faux: {faux}"
    except Exception as e:
        return f"Erreur apprentissage : {e}"
