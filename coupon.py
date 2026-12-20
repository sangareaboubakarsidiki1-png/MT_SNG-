# ======================================================
# coupon.py - MT-SNG - 232 lignes
# Role : Dessine 1 image par coupon, avec Pillow
# Pas de Canva, le bot fait tout seul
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
import os
import datetime
import tempfile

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
    profil = coupon.get("profil", coupon.get("htft", "-"))
    raison = coupon.get("raison", "Fatigue")
    score = coupon.get("score_final", coupon.get("pourcent", 50.0))
    try:
        score_f = float(score)
    except Exception:
        score_f = 50.0
    niveau = coupon.get("niveau", "SUR" if score_f >= 40 else "PRUDENT")
    if niveau == "PRUDENT":
        mise_txt = "PRUDENT - Mise / 2 - Joue petit"
    else:
        mise_txt = "SUR - Mise normale"
    # --- Image 1080 x 1350 ---
    W, H = 1080, 1350
    img = Image.new("RGB", (W, H), COULEUR_FOND)
    draw = ImageDraw.Draw(img)
    fonts = get_fonts()
    couleur_profil = get_couleur_profil(profil)
    # Bandeau haut couleur profil
    draw.rectangle([0, 0, W, 18], fill=couleur_profil)
    # Titre
    draw.text((60, 50), "MT-SNG", font=fonts["titre"], fill=COULEUR_BLANC)
    draw.text((60, 130), heure_abidjan_str(), font=fonts["sous"], fill=COULEUR_GRIS)
    draw.text((60, 165), "Saison 2026-2027", font=fonts["sous"], fill=COULEUR_GRIS)
    # Ligne
    draw.line([(60, 220), (W-60, 220)], fill=COULEUR_LIGNE, width=2)
    # Equipes
    draw.text((60, 260), str(domicile), font=fonts["equipe"], fill=COULEUR_BLANC)
    draw.text((60, 310), "vs", font=fonts["info"], fill=COULEUR_GRIS)
    draw.text((60, 350), str(exterieur), font=fonts["equipe"], fill=COULEUR_BLANC)
    # Profil gros
    draw.rectangle([60, 460, W-60, 650], fill=(255, 255, 255))
    draw.text((90, 480), str(profil), font=fonts["profil"], fill=couleur_profil)
    draw.text((90, 580), f"{score_f:.0f}% - {niveau}", font=fonts["info"], fill=(10, 26, 58))
    # Infos
    draw.text((60, 700), f"Raison : {raison}", font=fonts["info"], fill=COULEUR_BLANC)
    draw.text((60, 745), mise_txt, font=fonts["info"], fill=COULEUR_ORANGE)
    # Explication raison
    expl = EXPLICATIONS.get(str(raison), EXPLICATIONS["Fatigue"])
    l1, l2 = couper_texte(expl, 7)
    draw.text((60, 820), l1, font=fonts["petit"], fill=COULEUR_GRIS)
    draw.text((60, 850), l2, font=fonts["petit"], fill=COULEUR_GRIS)
    # 4 raisons a droite en bas
    draw.line([(60, 950), (W-60, 950)], fill=COULEUR_LIGNE, width=2)
    draw.text((60, 980), "Pourquoi ce retournement ?", font=fonts["info"], fill=COULEUR_BLANC)
    y = 1030
    for k in ["Fatigue", "Entraineur", "Contre", "Forme"]:
        mark = ">>" if k == str(raison) else "-"
        draw.text((60, y), f"{mark} {k}", font=fonts["petit"], fill=COULEUR_GRIS)
        y += 35
    # Bas
    draw.text((60, 1210), "MT-SNG - @Mtsngbot - Kukul Xibal", font=fonts["petit"], fill=COULEUR_GRIS)
    draw.text((60, 1240), "Il se souvient, il n'oublie jamais", font=fonts["petit"], fill=COULEUR_GRIS)
    # --- FIN QUI MANQUAIT : Sauve en fichier /tmp/ pour main.py ---
    try:
        # On cree un nom unique pour ne pas ecraser le coupon d'avant
        safe_dom = str(domicile).replace(" ", "_")[:20]
        safe_ext = str(exterieur).replace(" ", "_")[:20]
        nom = f"mt_sng_{safe_dom}_vs_{safe_ext}_{niveau}_{int(score_f)}.png"
        chemin = os.path.join(tempfile.gettempdir(), nom)
        img.save(chemin, "PNG")
        print(f"[coupon] Image sauvee : {chemin}", flush=True)
        return chemin
    except Exception as e:
        print(f"[coupon] Erreur sauvegarde image : {e}", flush=True)
        return None

def creer_images_pour_coupons(coupons):
    """Prend la liste des coupons, renvoie la liste des chemins d'images. C'est ce que main.py attend."""
    images = []
    for c in coupons:
        try:
            chemin = creer_image_un_coupon(c)
            if chemin:
                images.append(chemin)
            else:
                images.append(None)
        except Exception as e:
            print(f"[coupon] Erreur image coupon : {e}", flush=True)
            images.append(None)
    return images￼Enter==================================================
# coupon.py - MT-SNG - 232 lignes
# Role : Dessine 1 image par coupon, avec Pillow
# Pas de Canva, le bot fait tout seul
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
import os
import datetime
import tempfile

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
