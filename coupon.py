# ======================================================
# coupon.py - MT-SNG - 232 lignes
# Role : Dessine 1 image par coupon, avec Pillow
# Pas de Canva, le bot fait tout seul
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX :
# 1. Titre MT-SNG + date + heure + saison
# 2. RAISON + CONFIANCE, pas POSS + SHOTS
# 3. Chaque coupon = 1 image seule + sa couleur
# 4. A droite, les 4 raisons
# 5. Fond bleu nuit, texte blanc
# 6. En bas : MT-SNG - @Mtsngbot - Kukul Xibal
# CORRECTION 10/12 : On sauve en fichier /tmp/ pour main.py, pas en BytesIO
# CORRECTION 12/12 : On affiche NIVEAU SUR / PRUDENT + Mise, et 1 ou 2 coupons, pas 3
# ======================================================
import io
import os
import datetime
import tempfile

# --- Heure Abidjan ---
try:
    from zoneinfo import ZoneInfo
    FUSEAU_ABIDJAN = ZoneInfo("Africa/Abidjan")
except Exception:
    FUSEAU_ABIDJAN = None

def heure_abidjan_str():
    if FUSEAU_ABIDJAN:
        return datetime.datetime.now(FUSEAU_ABIDJAN).strftime("%H:%M - %d %b %Y")
    return datetime.datetime.now().strftime("%H:%M - %d %b %Y")

COULEURS_PROFIL = {
    "V1/V2": (239, 68, 68),
    "V2/V1": (249, 115, 22),
    "V1/2X": (34, 197, 94),
    "V2/1X": (59, 130, 246),
    "-": (148, 163, 184),
}
COULEUR_FOND = (10, 26, 58)
COULEUR_BLANC = (255, 255, 255)
COULEUR_GRIS = (148, 163, 184)
COULEUR_LIGNE = (30, 58, 95)
COULEUR_ORANGE = (255, 165, 0)

EXPLICATIONS = {
    "Fatigue": "Fatigue en 2e MT, banc faible, elle craque a la fin",
    "Entraineur": "Entraineur qui change tout a la MT, il renverse",
    "Contre": "Laisse le ballon en 1e MT, contre en 2e MT",
    "Public": "Public pousse a domicile en 2e MT, elle revient",
    "Forme": "Forme 2e MT tres forte, elle finit toujours fort",
}

def get_couleur_profil(profil):
    if not profil:
        return COULEURS_PROFIL["-"]
    profil = str(profil).strip().upper()
    return COULEURS_PROFIL.get(profil, COULEURS_PROFIL["-"])

def get_fonts():
    try:
        from PIL import ImageFont
        return {
            "titre": ImageFont.truetype("DejaVuSans-Bold.ttf", 62),
            "sous": ImageFont.truetype("DejaVuSans.ttf", 26),
            "equipe": ImageFont.truetype("DejaVuSans-Bold.ttf", 36),
            "profil": ImageFont.truetype("DejaVuSans-Bold.ttf", 78),
            "info": ImageFont.truetype("DejaVuSans.ttf", 28),
            "petit": ImageFont.truetype("DejaVuSans.ttf", 22),
        }
    except Exception:
        from PIL import ImageFont
        f = ImageFont.load_default()
        return {"titre": f, "sous": f, "equipe": f, "profil": f, "info": f, "petit": f}

def couper_texte(texte, max_mots=7):
    mots = str(texte).split()
    ligne1 = " ".join(mots[:max_mots])
    ligne2 = " ".join(mots[max_mots:])
    return ligne1, ligne2

def creer_image_un_coupon(coupon):
    """Cree 1 image pour 1 coupon seul. Renvoie le CHEMIN du fichier, pour main.py."""
    try:
        from PIL import Image, ImageDraw
    except Exception as e:
        print(f"[coupon] Pillow manquant : {e}", flush=True)
        return None
    domicile = coupon.get("domicile", "ASEC Mimosas")
    exterieur = coupon.get("exterieur", "Africa Sports")
    profil = coupon.get("profil
