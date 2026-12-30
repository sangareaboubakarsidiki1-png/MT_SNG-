# mt_sng_cerveau.py - CERVEAU - SCANNER + RECHERCHE + ANALYZER LIES
import os, traceback

def _est_doute(res, score):
    if 40 <= score <= 44:
        return True
    try:
        conf = float(res.get("confiance", 50))
    except Exception:
        conf = 50
    return 45 <= conf <= 55

def generer_coupons_et_images(memoire=None, seuil_min=30):
    coupons, images = [], []
    try:
        from scanner import scanner_matchs_du_jour
        matchs = scanner_matchs_du_jour() or []
        print(f"[cerveau] Scanner 24h a trouve : {len(matchs)} matchs", flush=True)
        try:
            from analyzer import analyser_un_match as analyser_python
        except Exception as e:
            print(f"[cerveau] analyzer introuvable : {e}", flush=True)
            analyser_python = None

        resultats = []
        for m in matchs[:10]:
            A = m.get("domicile", "")
            B = m.get("exterieur", "")
            if not A or not B:
                continue
            ligue = m.get("ligue", "")
            championnat = m.get("championnat", ligue)
            try:
                infos = {"ligue": ligue, "championnat": championnat,
                         "date": m.get("date", ""), "heure": m.get("heure", "")}
                try:
                    from recherche import chercher_infos_match, trier_infos, extraire_infos
                    brut = chercher_infos_match(A, B)
                    trie = trier_infos(brut, A, B)
                    infos.update(extraire_infos(trie, A, B) or {})
                    print(f"[cerveau] Recherche OK {A} vs {B} : {len(trie)} caracteres tries", flush=True)
                except Exception as e:
                    print(f"[cerveau] Recherche bug {A} vs {B} : {e}", flush=True)

                if analyser_python:
                    res = analyser_python(A, B, infos, memoire) or {}
                else:
                    res = {"profil": "V1/2X", "raison": "Forme", "pourcent": 35.0,
                           "confiance": 50.0, "pct_V1": 35, "pct_N": 30, "pct_V2": 35}

                pourcent = float(res.get("pourcent", res.get("score_final", 0)) or 0)
                if pourcent < seuil_min:
                    print(f"[cerveau] Rejete {A} vs {B} : {pourcent}% < {seuil_min}%", flush=True)
                    continue

                donnees_ok = bool(m.get("donnees_ok", False))
                res.update({"domicile": A, "exterieur": B, "ligue": ligue,
                            "championnat": championnat, "date": m.get("date", ""),
                            "heure": m.get("heure", ""), "source": m.get("source", "AUCUNE"),
                            "donnees_ok": donnees_ok, "score_final": pourcent, "pourcent": pourcent})

                if not donnees_ok:
                    res["niveau"] = "PRUDENT"
                    res["niveau_detail"] = "PRUDENT - Sans donnees - Mise / 2 - Ne joue pas gros"
                elif pourcent >= 40 and not _est_doute(res, pourcent):
                    res["niveau"] = "SUR"
                    res["niveau_detail"] = "SUR - Avec donnees - Mise normale"
                elif pourcent >= 40:
                    res["niveau"] = "PRUDENT"
                    res["niveau_detail"] = "PRUDENT - Avec donnees - Match doute - Mise / 2"
                else:
                    res["niveau"] = "PRUDENT"
                    res["niveau_detail"] = "PRUDENT - Avec donnees - Mise / 2"
                resultats.append(res)
            except Exception as e:
                print(f"[cerveau] Erreur match {A} vs {B} : {e}", flush=True)
                traceback.print_exc()
                continue

        coupons = sorted(resultats, key=lambda x: x.get("score_final", 0), reverse=True)[:2]
        print(f"[cerveau] Coupons finaux : {len(coupons)} / 2 max", flush=True)
        for c in coupons:
            print(f"[cerveau] Coupon : {c['domicile']} vs {c['exterieur']} - {c.get('championnat')} - {c.get('heure')} Abidjan - {c['score_final']}% - {c['niveau']} - {c.get('profil')}", flush=True)

        images = [None] * len(coupons)
        if coupons:
            try:
                from coupon import creer_images_pour_coupons
                imgs = creer_images_pour_coupons(coupons) or []
                for i in range(min(len(imgs), len(coupons))):
                    images[i] = imgs[i]
            except Exception as e:
                print(f"[cerveau] Erreur images : {e}", flush=True)
    except Exception as e:
        print(f"[cerveau] Erreur generer_coupons : {e}", flush=True)
        traceback.print_exc()
    return coupons, images

def apprendre_22h():
    return apprendre_22h_sync()

def apprendre_22h_sync():
    try:
        from database import charger_memoire, sauvegarder_memoire
        memoire = charger_memoire()
        predictions = memoire.get("predictions", [])
        vrai = sum(1 for p in predictions if p.get("resultat") == "Vrai")
        faux = sum(1 for p in predictions if p.get("resultat") == "Faux")
        attente = sum(1 for p in predictions if p.get("resultat") in (None, "En attente"))
        decides = vrai + faux
        reussite = round((vrai / decides) * 100, 1) if decides > 0 else 0
        memoire["stats"] = {"total": decides, "vrai": vrai, "faux": faux,
                            "en_attente": attente, "reussite": reussite}
        sauvegarder_memoire(memoire)
        return (f"Apprentissage termine.\nDecides: {decides} - Vrai: {vrai} - Faux: {faux}\n"
                f"En attente: {attente}\nReussite: {reussite}%")
    except Exception as e:
        return f"Erreur apprentissage : {e}"
