# mt_sng_cerveau.py - CERVEAU - VERSION CORRIGEE POUR main.py + IMAGES
import os

def generer_coupons_et_images(memoire=None, seuil_min=40):
    coupons = []
    images = []
    try:
        from mt_sng import analyser_un_match
        matchs = [
            ("Marseille", "Nice"),
            ("PSG", "Monaco"),
        ]
        for A, B in matchs:
            try:
                res = analyser_un_match(A, B)
                pourcent = float(res.get("pourcent", 0))
                if pourcent >= seuil_min:
                    res["score_final"] = pourcent
                    if pourcent >= 40:
                        res["niveau"] = "SUR"
                    else:
                        res["niveau"] = "PRUDENT"
                    coupons.append(res)
            except Exception as e:
                print(f"[cerveau] Erreur match {A} vs {B} : {e}", flush=True)
                continue
        # --- FIN QUI MANQUAIT : On cree les images avec coupon.py ---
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
        if total > 0:
            reussite = round((vrai / total) * 100, 1)
        else:
            reussite = 0
        memoire["stats"] = {"total": total, "vrai": vrai, "faux": faux, "reussite": reussite}
        sauvegarder_memoire(memoire)
        print(f"[cerveau] Apprentissage 22:00 OK - Total: {total} Vrai: {vrai} Faux: {faux}", flush=True)
        return f"Apprentissage termine. Total: {total}, Vrai: {vrai}, Faux: {faux}"
    except Exception as e:
        print(f"[cerveau] Erreur apprentissage : {e}", flush=True)
        return f"Erreur apprentissage : {e}"
