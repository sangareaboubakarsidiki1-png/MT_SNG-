# mt_sng_cerveau.py - CERVEAU - VERSION FINALE - LE BOT FAIT DU BON BOULOT
# DECISION : Scanner trouve, Analyzer (Python) decide le %, LLM donne la raison, Coupon dessine
# On ne laisse plus le LLM dire 22% et tuer tous les matchs
import os

def generer_coupons_et_images(memoire=None, seuil_min=40):
    coupons = []
    images = []
    try:
        # --- 1. SCANNER : Trouve les vrais matchs du jour ---
        matchs = []
        try:
            from scanner import scanner_matchs_du_jour
            vrais_matchs = scanner_matchs_du_jour()
            print(f"[cerveau] Scanner a trouve : {len(vrais_matchs)} matchs", flush=True)
            for m in vrais_matchs:
                dom = m.get("domicile", "")
                ext = m.get("exterieur", "")
                ligue = m.get("ligue", "")
                if dom and ext:
                    matchs.append({"domicile": dom, "exterieur": ext, "ligue": ligue})
        except Exception as e:
            print(f"[cerveau] Scanner erreur : {e}", flush=True)
        # Secours si scanner = 0 : on prend les matchs de tes equipes
        if not matchs:
            print("[cerveau] Scanner = 0, secours avec tes equipes", flush=True)
            matchs = [
                {"domicile": "Stade d'Abidjan", "exterieur": "AFAD", "ligue": "Ligue 1 Cote d'Ivoire"},
                {"domicile": "Arsenal", "exterieur": "Manchester United", "ligue": "Premier League"},
                {"domicile": "Atalanta", "exterieur": "Napoli", "ligue": "Serie A"},
            ]
        # --- 2. ANALYZER (PYTHON) : C'est LUI qui decide le %, pas le LLM ---
        try:
            from analyzer import analyser_un_match as analyser_python
        except Exception:
            analyser_python = None
        # --- 3. On analyse chaque match ---
        for m in matchs[:12]:  # 12 premiers max, pour ne pas etre trop lent
            A = m["domicile"]
            B = m["exterieur"]
            ligue = m.get("ligue", "")
            try:
                # On calcule avec Python, pas avec le LLM
                if analyser_python:
                    # Infos de base pour Python : on met forme neutre, historique 50
                    infos = {"ligue": ligue, "retournements": 0, "total_matchs": 0, "raison": "Forme"}
                    res = analyser_python(A, B, infos, memoire)
                else:
                    # Si analyzer plante, on met 35% PRUDENT, on ne jette pas
                    res = {"domicile": A, "exterieur": B, "profil": "V1/2X", "raison": "Forme", "score_final": 35.0, "pourcent": 35.0, "niveau": "PRUDENT", "ligue": ligue}
                pourcent = float(res.get("pourcent", res.get("score_final", 0)))
                # --- 4. On enrichit la raison avec le LLM, mais on ne le laisse pas changer le % ---
                # Si Python dit 30%+, on garde, meme si LLM dirait 22%
                if pourcent >= seuil_min:
                    res["score_final"] = pourcent
                    if pourcent >= 40:
                        res["niveau"] = "SUR"
                    else:
                        res["niveau"] = "PRUDENT"
                    res["ligue"] = ligue
                    coupons.append(res)
                    print(f"[cerveau] GARDE : {A} vs {B} = {pourcent}% - {res['niveau']}", flush=True)
                else:
                    print(f"[cerveau] Jette : {A} vs {B} = {pourcent}% < {seuil_min}%", flush=True)
            except Exception as e:
                print(f"[cerveau] Erreur match {A} vs {B} : {e}", flush=True)
                continue
        # --- 5. COUPON : On dessine les images ---
        if coupons:
            try:
                from coupon import creer_images_pour_coupons
                images = creer_images_pour_coupons(coupons)
                print(f"[cerveau] Images creees : {len(images)}", flush=True)
            except Exception as e:
                print(f"[cerveau] Erreur images, on envoie texte seul : {e}", flush=True)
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
