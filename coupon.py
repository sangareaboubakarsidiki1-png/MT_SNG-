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
# ======================================================
# Sommaire :
# 1. Imports
# 2. Couleurs par profil
# 3. Explications des raisons
# 4. creer_image_un_coupon
# 5. creer_image_mt_sng
# 6. creer_images_tous_coupons
# ======================================================
import io
import datetime

# ------------------------------------------------------
# 2. COULEURS PAR PROFIL - TON IDEE
# ------------------------------------------------------
# Chaque coupon a sa couleur, pour voir tout de suite
# V1/V2 = Rouge, violent
# V2/V1 = Orange, retournement domicile
# V1/2X = Vert, le plus sur
# V2/1X = Bleu, domicile qui revient
COULEURS_PROFIL = {
    "V1/V2": (239, 68, 68),
    "V2/V1": (249, 115, 22),
    "V1/2X": (34, 197, 94),
    "V2/1X": (59, 130, 246),
    "-": (148, 163, 184),
}
# Fond bleu nuit
COULEUR_FOND = (10, 26, 58)
COULEUR_BLANC = (255, 255, 255)
COULEUR_GRIS = (148, 163, 184)
COULEUR_LIGNE = (30, 58, 95)

# ------------------------------------------------------
# 3. EXPLICATIONS DES 4 RAISONS - IDEE 7
# ------------------------------------------------------
EXPLICATIONS = {
    "Fatigue": "Fatigue en 2e MT, banc faible, elle craque a la fin",
    "Entraineur": "Entraineur qui change tout a la MT, il renverse",
    "Contre": "Laisse le ballon en 1e MT, contre en 2e MT",
    "Public": "Public pousse a domicile en 2e MT, elle revient",
    "Forme": "Forme 2e MT tres forte, elle finit toujours fort",
}

def get_couleur_profil(profil):
    """Renvoie la couleur du profil."""
    if not profil:
        return COULEURS_PROFIL["-"]
    profil = str(profil).strip().upper()
    return COULEURS_PROFIL.get(profil, COULEURS_PROFIL["-"])

def get_fonts():
    """Charge les polices, sinon police par defaut."""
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
    """Coupe un texte en 2 lignes, pour ne pas depasser."""
    mots = str(texte).split()
    ligne1 = " ".join(mots[:max_mots])
    ligne2 = " ".join(mots[max_mots:])
    return ligne1, ligne2

# ------------------------------------------------------
# 4. CREER 1 IMAGE POUR 1 COUPON SEUL
# ------------------------------------------------------
def creer_image_un_coupon(coupon):
    """
    Cree 1 image pour 1 coupon seul.
    1 coupon = 1 image, avec sa couleur.
    Renvoie un BytesIO, pret pour Telegram.
    """
    try:
        from PIL import Image, ImageDraw
    except Exception as e:
        print(f"[coupon] Pillow manquant : {e}", flush=True)
        return None
    # Donnees du coupon, avec valeurs par defaut
    domicile = coupon.get("domicile", "ASEC Mimosas")
    exterieur = coupon.get("exterieur", "Africa Sports")
    profil = coupon.get("profil", coupon.get("htft", "V1/2X"))
    raison = coupon.get("raison", "Fatigue")
    confiance = coupon.get("confiance", 62)
    score_mt = coupon.get("score_mt", "1-0")
    saison = coupon.get("saison", "2026-2027")
    # Couleur selon profil
    couleur = get_couleur_profil(profil)
    fonts = get_fonts()
    # Taille image, lisible sur telephone
    W, H = 1000, 640
    img = Image.new("RGB", (W, H), COULEUR_FOND)
    draw = ImageDraw.Draw(img)
    # Barre couleur en haut
    draw.rectangle([0, 0, W, 12], fill=couleur)
    # 1. Titre MT-SNG
    draw.text((40, 30), "MT-SNG", fill=couleur, font=fonts["titre"])
    draw.text((40, 105), "Retournements - HT/FT", fill=COULEUR_GRIS, font=fonts["sous"])
    # Date + heure + saison, a droite
    now = datetime.datetime.now().strftime("%H:%M - %d %b %Y")
    draw.text((620, 40), now, fill=COULEUR_BLANC, font=fonts["petit"])
    draw.text((620, 70), f"Saison {saison}", fill=COULEUR_GRIS, font=fonts["petit"])
    # Ligne separation
    draw.line([(40, 145), (960, 145)], fill=COULEUR_LIGNE, width=2)
    # 2. Equipes
    draw.text((40, 175), f"{domicile}", fill=COULEUR_BLANC, font=fonts["equipe"])
    draw.text((40, 220), f"vs {exterieur}", fill=COULEUR_GRIS, font=fonts["equipe"])
    # 3. Profil en gros, avec sa couleur
    draw.text((40, 290), str(profil), fill=couleur, font=fonts["profil"])
    draw.text((40, 385), f"Score MT : {score_mt}", fill=COULEUR_BLANC, font=fonts["info"])
    # 4. RAISON + CONFIANCE, TES CHOIX
    draw.text((520, 290), f"RAISON : {raison}", fill=COULEUR_BLANC, font=fonts["info"])
    draw.text((520, 330), f"CONFIANCE : {confiance}%", fill=couleur, font=fonts["info"])
    # Explication de la raison
    explication = EXPLICATIONS.get(str(raison), "Equipe forte en 2e MT, elle renverse le match")
    ligne1, ligne2 = couper_texte(explication, 7)
    draw.text((520, 375), ligne1, fill=COULEUR_GRIS, font=fonts["petit"])
    draw.text((520, 400), ligne2, fill=COULEUR_GRIS, font=fonts["petit"])
    # 5. Profils autorises
    draw.line([(40, 470), (960, 470)], fill=COULEUR_LIGNE, width=2)
    draw.text((40, 490), "PROFILS : V1/V2 | V2/V1 | V1/2X | V2/1X", fill=COULEUR_BLANC, font=fonts["petit"])
    draw.text((40, 515), "Pas de V1/V1, pas de V2/V2", fill=COULEUR_GRIS, font=fonts["petit"])
    # 6. En bas : Nom du bot + Kukul Xibal
    draw.text((40, 560), "MT-SNG - @Mtsngbot - Kukul Xibal", fill=couleur, font=fonts["info"])
    draw.text((40, 595), "1 coupon = 1 image, choisis ton coupon", fill=COULEUR_GRIS, font=fonts["petit"])
    # Sauvegarde en memoire, pour Telegram
    buf = io.BytesIO()
    nom = str(profil).replace("/", "_")
    buf.name = f"mt_sng_{nom}.png"
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf

# ------------------------------------------------------
# 5. POUR COMPATIBILITE AVEC main.py
# ------------------------------------------------------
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

# ------------------------------------------------------
# 6. CREER 1 IMAGE PAR COUPON
# ------------------------------------------------------
def creer_images_tous_coupons(liste_coupons):
    """Cree 1 image par coupon. 3 coupons = 3 images."""
    images = []
    if not liste_coupons:
        return images
    for c in liste_coupons:
        img = creer_image_un_coupon(c)
        if img:
            images.append(img)
    return images
