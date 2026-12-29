# coupon.py - MT-SNG - VERSION FINALE - SANS EMOJI SUR L'IMAGE (sinon carres)
from PIL import Image, ImageDraw, ImageFont
import os

def _font(taille):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", taille)
    except Exception:
        return ImageFont.load_default()

def creer_images_pour_coupons(coupons):
    images = []
    for idx, c in enumerate(coupons):
        try:
            W, H = 1080, 1350
            img = Image.new("RGB", (W, H), (18, 24, 38))
            d = ImageDraw.Draw(img)
            d.rectangle([0, 0, W, 120], fill=(0, 180, 90))
            d.text((40, 30), "MT-SNG", font=_font(52), fill=(255, 255, 255))
            d.text((40, 85), "Il se souvient, il n'oublie jamais", font=_font(22), fill=(255, 255, 255))
            y = 150
            championnat = c.get("championnat", c.get("ligue", ""))
            d.text((40, y), f"{championnat}", font=_font(28), fill=(255, 215, 0))
            y += 50
            date_match = c.get("date", "")
            heure_match = c.get("heure", "")
            if date_match and heure_match:
                d.text((40, y), f"{date_match} - {heure_match} Abidjan", font=_font(28), fill=(255, 255, 255))
                y += 50
            d.text((40, y), f"{c.get('domicile','')} vs {c.get('exterieur','')}", font=_font(36), fill=(255, 255, 255))
            y += 60
            niveau = c.get("niveau", "PRUDENT")
            couleur = (0, 200, 100) if niveau == "SUR" else (255, 165, 0)
            d.text((40, y), f"{c.get('profil','')} - {niveau}", font=_font(32), fill=couleur)
            y += 55
            d.text((40, y), f"Score : {c.get('score_final',0)}% - {niveau}", font=_font(30), fill=(255, 255, 255))
            y += 50
            v1 = c.get("pct_V1", 0)
            n_pct = c.get("pct_N", 0)
            v2 = c.get("pct_V2", 0)
            d.text((40, y), f"V1 {v1}% - N {n_pct}% - V2 {v2}%", font=_font(28), fill=(200, 200, 200))
            y += 50
            d.text((40, y), f"{c.get('raison','')}", font=_font(26), fill=(255, 255, 255))
            y += 50
            d.text((40, y), f"{c.get('niveau_detail','')}", font=_font(24), fill=(255, 215, 0))
            y += 60
            d.text((40, y), f"Coupon {idx+1}/{len(coupons)}", font=_font(26), fill=(150, 150, 150))
            d.rectangle([0, H-80, W, H], fill=(0, 180, 90))
            d.text((40, H-60), "MT-SNG - Joue petit, ne force pas", font=_font(22), fill=(255, 255, 255))
            chemin = f"/tmp/coupon_{idx}.png"
            img.save(chemin)
            images.append(chemin)
        except Exception as e:
            print(f"[coupon] Erreur image {idx} : {e}", flush=True)
            images.append(None)
    return images
