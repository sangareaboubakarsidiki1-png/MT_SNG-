# coupon.py - MT-SNG - SANS EMOJI SUR L'IMAGE (sinon carres)
from PIL import Image, ImageDraw, ImageFont
import os, textwrap

_CHEMINS_POLICE = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "DejaVuSans-Bold.ttf",
]

def _font(taille):
    for chemin in _CHEMINS_POLICE:
        try:
            if os.path.exists(chemin):
                return ImageFont.truetype(chemin, taille)
        except Exception:
            continue
    try:
        return ImageFont.load_default(size=taille)
    except Exception:
        return ImageFont.load_default()

def _ecrire(d, texte, y, taille, couleur, largeur_chars=38, interligne=8):
    for ligne in textwrap.wrap(str(texte or ""), width=largeur_chars) or [""]:
        d.text((40, y), ligne, font=_font(taille), fill=couleur)
        y += taille + interligne
    return y

def creer_images_pour_coupons(coupons):
    images = []
    for idx, c in enumerate(coupons):
        try:
            W, H = 1080, 1350
            img = Image.new("RGB", (W, H), (18, 24, 38))
            d = ImageDraw.Draw(img)
            d.rectangle([0, 0, W, 140], fill=(0, 180, 90))
            d.text((40, 25), "MT-SNG", font=_font(52), fill=(255, 255, 255))
            d.text((40, 92), "Il se souvient, il n'oublie jamais", font=_font(24), fill=(255, 255, 255))

            y = 175
            y = _ecrire(d, c.get("championnat", c.get("ligue", "")), y, 30, (255, 215, 0), 42)
            if c.get("date") and c.get("heure"):
                y = _ecrire(d, f"{c['date']} - {c['heure']} Abidjan", y, 28, (255, 255, 255), 42)
            y += 15
            y = _ecrire(d, f"{c.get('domicile','')} vs {c.get('exterieur','')}", y, 40, (255, 255, 255), 30)
            y += 20
            niveau = c.get("niveau", "PRUDENT")
            couleur = (0, 200, 100) if niveau == "SUR" else (255, 165, 0)
            y = _ecrire(d, f"{c.get('profil','')} - {niveau}", y, 36, couleur, 34)
            y = _ecrire(d, f"Indice : {c.get('score_final',0)}% - {niveau}", y, 30, (255, 255, 255), 42)
            y = _ecrire(d, f"V1 {c.get('pct_V1',0)}% - N {c.get('pct_N',0)}% - V2 {c.get('pct_V2',0)}%",
                        y, 28, (200, 200, 200), 42)
            y += 15
            y = _ecrire(d, c.get("raison", ""), y, 27, (255, 255, 255), 44)
            y += 10
            y = _ecrire(d, c.get("niveau_detail", ""), y, 25, (255, 215, 0), 46)
            y += 20
            _ecrire(d, f"Coupon {idx+1}/{len(coupons)}", min(y, H - 160), 26, (150, 150, 150), 42)

            d.rectangle([0, H - 80, W, H], fill=(0, 180, 90))
            d.text((40, H - 55), "MT-SNG - Joue petit, ne force pas", font=_font(24), fill=(255, 255, 255))
            chemin = f"/tmp/coupon_{idx}.png"
            img.save(chemin)
            images.append(chemin)
        except Exception as e:
            print(f"[coupon] Erreur image {idx} : {e}", flush=True)
            images.append(None)
    return images
