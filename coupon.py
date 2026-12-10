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
# ======================================================
import io
import os
import datetime
import tempfile

# --- CORRIGE : Heure Abidjan ---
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
    profil = coupon.get("profil", coupon.get("htft", "V1/2X"))
    raison = coupon.get("raison", "Fatigue")
    # CORRIGE : On prend score_final si present, sinon confiance
    confiance = coupon.get("score_final", coupon.get("confiance", 62))
    score_mt = coupon.get("score_mt", "1-0")
    saison = coupon.get("saison", "2026-2027")

    couleur = get_couleur_profil(profil)
    fonts = get_fonts()
    W, H = 1000, 640
    img = Image.new("RGB", (W, H), COULEUR_FOND)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, W, 12], fill=couleur)
    draw.text((40, 30), "MT-SNG", fill=couleur, font=fonts["titre"])
    draw.text((40, 105), "Retournements - HT/FT", fill=COULEUR_GRIS, font=fonts["sous"])
    now = heure_abidjan_str()
    draw.text((620, 40), now, fill=COULEUR_BLANC, font=fonts["petit"])
    draw.text((620, 70), f"Saison {saison}", fill=COULEUR_GRIS, font=fonts["petit"])
    draw.line([(40, 145), (960, 145)], fill=COULEUR_LIGNE, width=2)
    draw.text((40, 175), f"{domicile}", fill=COULEUR_BLANC, font=fonts["equipe"])
    draw.text((40, 220), f"vs {exterieur}", fill=COULEUR_GRIS, font=fonts["equipe"])
    draw.text((40, 290), str(profil), fill=couleur, font=fonts["profil"])
    draw.text((40, 385), f"Score MT : {score_mt}", fill=COULEUR_BLANC, font=fonts["info"])
    draw.text((520, 290), f"RAISON : {raison}", fill=COULEUR_BLANC, font=fonts["info"])
    draw.text((520, 330), f"CONFIANCE : {confiance}%", fill=couleur, font=fonts["info"])
    explication = EXPLICATIONS.get(str(raison), "Equipe forte en 2e MT, elle renverse le match")
    ligne1, ligne2 = couper_texte(explication, 7)
    draw.text((520, 375), ligne1, fill=COULEUR_GRIS, font=fonts["petit"])
    draw.text((520, 400), ligne2, fill=COULEUR_GRIS, font=fonts["petit"])
    draw.line([(40, 470), (960, 470)], fill=COULEUR_LIGNE, width=2)
    draw.text((40, 490), "PROFILS : V1/V2 | V2/V1 | V1/2X | V2/1X", fill=COULEUR_BLANC, font=fonts["petit"])
    draw.text((40, 515), "Pas de V1/V1, pas de V2/V2", fill=COULEUR_GRIS, font=fonts["petit"])
    draw.text((40, 560), "MT-SNG - @Mtsngbot - Kukul Xibal", fill=couleur, font=fonts["info"])
    draw.text((40, 595), "1 coupon = 1 image, choisis ton coupon", fill=COULEUR_GRIS, font=fonts["petit"])

    # CORRIGE : On sauve en fichier /tmp/ et on renvoie le chemin, pour main.py
    try:
        nom = str(profil).replace("/", "_")
        # Nom unique avec heure pour ne pas ecraser
        horodatage = datetime.datetime.now().strftime("%H%M%S")
        chemin = os.path.join(tempfile.gettempdir(), f"mt_sng_{nom}_{horodatage}.png")
        img.save(chemin, format="PNG")
        return chemin
    except Exception as e:
        print(f"[coupon] Erreur sauvegarde image : {e}", flush=True)
        # Secours : on renvoie BytesIO si fichier impossible
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        return buf

def creer_image_mt_sng(liste_coupons):
    """Ancien nom, pour que main.py ne plante pas."""
    if not liste_coupons:
        return None
    if isinstance(liste_coupons, list):
        if len(liste_coupons) == 0:
            return None
        return creer_image_un_coupon(liste_coupons[0])
    if isinstance(liste_coupons, dict):
        return creer_image_un_coupon(liste_coupons)
    return None

def creer_images_tous_coupons(liste_coupons):
    """Cree 1 image par coupon. 3 coupons = 3 images. Renvoie liste de chemins."""
    images = []
    if not liste_coupons:
        return images
    for c in liste_coupons:
        img = creer_image_un_coupon(c)
        if img:
            images.append(img)
    return images
