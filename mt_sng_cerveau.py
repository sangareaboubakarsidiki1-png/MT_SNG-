# mt_sng_cerveau.py - CERVEAU - SCANNER + RECHERCHE + ANALYZER LIES
import os

def _est_doute(res, score):
    if 40 <= score <= 44:
        return True
    conf = float(res.get("confiance", 50))
    if 45 <= conf <= 55:
        return True
    return False

def generer_coupons_et_images(memoire=None, seuil_min=30):
    coupons, images = [], []
    try:
        from scanner import scanner_matchs_du_jour
        matchs = scanner_matchs_du_jour()
        print(f"[cerveau] Scanner 24h a trouve : {len(matchs)} matchs", flush=True)

        try:
            from analyzer import analyser_un_match as analyser_python
        except Exception as e:
            print(f"[cerveau] analyzer introuvable : {e}", flush=True)
            analyser_python = None

        resultats = []
        for m in matchs[:4]:
            A = m.get("domicile", "")
            B = m.get("exterieur", "")
            ligue = m.get("ligue", "")
            championnat = m.get("championnat", ligue)
            date_match = m.get("date", "")
            heure_match = m.get("heure", "")
            donnees_ok = m.get("donnees_ok", False)
            source = m.get("source", "AUCUNE")
            if not A or not B:
                continue
            try:
                # --- RECHERCHE LIEE : Tavily + DuckDuckGo + RSS + Tri ---
                infos = {"ligue": ligue}
                try:
                    from recherche import chercher_infos_match, trier_infos, extraire_infos
                    brut = chercher_infos_match(A, B)
                    trie = trier_infos(brut, A, B)
                    infos.update(extraire_infos(trie, A, B))
                    print(f"[cerveau] Recherche OK {A} vs {B} : {len(trie)} caracteres tries - {infos}", flush=True)
                except Exception as e:
                    print(f"[cerveau] Recherche bug {A} vs {B} : {e}", flush=True)
                # --- FIN RECHERCHE ---

                if analyser_python:
                    res = analyser_python(A, B, infos, memoire)
                else:
                    res = {"domicile": A, "exterieur": B, "profil": "V1/2X", "raison": "Forme", "pourcent": 35.0, "confiance": 50.0, "pct_V1": 35, "pct_N": 30, "pct_V2": 35}

                pourcent = float(res.get("pourcent", res.get("score_final", 0)))
                res.update({
                    "domicile": A, "exterieur": B, "ligue": ligue,
                    "championnat": championnat, "date": date_match,
                    "heure": heure_match, "source": source,
                    "donnees_ok": donnees_ok, "score_final": pourcent,
                })

                if pourcent < seuil_min:
                    continue
                if not donnees_ok:
                    res["niveau"] = "PRUDENT"
                    res["niveau_detail"] = "PRUDENT - Sans données - Mise / 2 - Ne joue pas gros"
                elif pourcent >= 40 and not _est_doute(res, pourcent):
                    res["niveau"] = "SUR"
                    res["niveau_detail"] = "SUR - Avec données - Mise normale"
                elif pourcent >= 40:
                    res["niveau"] = "PRUDENT"
                    res["niveau_detail"] = "PRUDENT - Avec données - Match douté - Mise / 2"
                else:
                    res["niveau"] = "PRUDENT"
                    res["niveau_detail"] = "PRUDENT - Avec données - Mise / 2"
                resultats.append(res)

            except Exception as e:
                print(f"[cerveau] Erreur match {A} vs {B} : {e}", flush=True)
                continue

        coupons = sorted(resultats, key=lambda x: x.get("score_final", 0), reverse=True)[:2]
        print(f"[cerveau] Coupons finaux : {len(coupons)} / 2 max", flush=True)
        for c in coupons:
            print(f"[cerveau] Coupon : {c['domicile']} vs {c['exterieur']} - {c.get('championnat')} - {c.get('heure')} Abidjan - {c['score_final']}% - {c['niveau']} - {c.get('profil')}", flush=True)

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
        vrai = sum(1 for p in predictions if p.get("resultat") == "Vrai")
        faux = sum(1 for p in predictions if p.get("resultat") == "Faux")
        total = len(predictions)
        reussite = round((vrai / total) * 100, 1) if total > 0 else 0
        memoire["stats"] = {"total": total, "vrai": vrai, "faux": faux, "reussite": reussite}
        sauvegarder_memoire(memoire)
        return f"Apprentissage termine. Total: {total}, Vrai: {vrai}, Faux: {faux}"
    except Exception as e:
        return f"Erreur apprentissage : {e}"
