# mt_sng_cerveau.py - PETIT CERVEAU - Il apprend a 22:00
import datetime

try:
    from zoneinfo import ZoneInfo
    FUSEAU_ABIDJAN = ZoneInfo("Africa/Abidjan")
except Exception:
    FUSEAU_ABIDJAN = None

def apprendre_22h():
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
        memoire["stats"] = {"total": len(predictions), "vrai": vrai, "faux": faux}
        sauvegarder_memoire(memoire)
        print(f"[cerveau] Apprentissage 22:00 OK - Total: {len(predictions)} Vrai: {vrai} Faux: {faux}", flush=True)
        return True
    except Exception as e:
        print(f"[cerveau] Erreur apprentissage : {e}", flush=True)
        return False
