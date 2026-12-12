# ======================================================
# mt_sng.py - MT-SNG - VERSION CORRIGEE
# Role : Cerveau MT-SNG, 7 blocs + 10 questions
# Regle : 200 a 300 lignes max
# TES CHOIX :
# 1. 1 ou 2 matchs c'est bon, on ne force pas a 3
# 2. 7 blocs : 6 blocs + 1 bloc 2e MT
# 3. 10 questions : entraineur + caractere + buts 2e MT
# 4. Tavily = son Google, il ameliore sa connaissance
# 5. Il n'invente rien, s'il ne trouve pas, il met -
# 6. Correction Python, pas 2eme appel 8b
# CORRECTION 12/12 : Modele mort -> gpt-oss-20b + % SUR/PRUDENT/OBSERVATION
# - SUR 40%+ -> On envoie, mise normale
# - PRUDENT 30-39% -> On envoie, mise / 2
# - OBSERVATION 20-29% -> On N'ENVOIE PAS, juste appris a 22:00
# ======================================================
import os
import json

# ------------------------------------------------------
# 1. CONFIG - CLES RENDER, JAMAIS EN DUR
# ------------------------------------------------------
BRAIN_API_KEY = os.getenv("BRAIN_API_KEY", "").strip()
BRAIN_API_URL = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions").strip()
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "").strip()

# CORRECTION : llama-3.1-8b-instant est mort, on passe a gpt-oss-20b qui marche sur OpenRouter
MODELE_8B = "openai/gpt-oss-20b"
TEMPERATURE = 0.1

def get_config():
    """Verifie si les cles existent, sinon il dit Manquant."""
    if not BRAIN_API_KEY:
        return {"ok": False, "msg": "BRAIN_API_KEY Manquant sur Render"}
    if not TAVILY_API_KEY:
        return {"ok": True, "msg": "TAVILY manquant, on continue sans Tavily"}
    return {"ok": True, "msg": "OK"}

# ------------------------------------------------------
# 2. APPELER LE MODELE - IL PARLE AU MODELE
# ------------------------------------------------------
def appeler_llama(prompt):
    """Parle au modele, temperature 0.1, tres serieux. Si pas de cle, il renvoie vide, il n'invente pas."""
    if not BRAIN_API_KEY:
        return ""
    try:
        import urllib.request
        data = json.dumps({
            "model": MODELE_8B,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": TEMPERATURE,
            "max_tokens": 1200,
        }).encode("utf-8")
        req = urllib.request.Request(
            BRAIN_API_URL,
            data=data,
            headers={
                "Authorization": f"Bearer {BRAIN_API_KEY}",
                "Content-Type": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            resp = json.loads(r.read().decode("utf-8"))
            choix = resp.get("choices", [])
            if not choix:
                return ""
            return choix[0].get("message", {}).get("content", "")
    except Exception as e:
        print(f"[mt_sng] Erreur modele : {e}", flush=True)
        return ""

# ------------------------------------------------------
# 3. TAVILY - SON GOOGLE
# ------------------------------------------------------
def _tavily_search(query, time_range="month"):
    """C'est son Google, il cherche les infos actuelles."""
    if not TAVILY_API_KEY:
        return ""
    try:
        import urllib.request
        data = json.dumps({
            "api_key": TAVILY_API_KEY,
            "query": query,
            "search_depth": "basic",
            "time_range": time_range,
            "max_results": 5,
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://api.tavily.com/search",
            data=data,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            resp = json.loads(r.read().decode("utf-8"))
            textes = []
            for res in resp.get("results", [])[:5]:
                textes.append(str(res.get("content", "")))
            texte = "\n".join(textes)[:5000]
            return texte
    except Exception as e:
        print(f"[mt_sng] Erreur Tavily : {e}", flush=True)
        return ""

# ------------------------------------------------------
# 3bis. CALCUL % - CORRECTION 12/12 - PYTHON, PAS 2e APPEL
# ------------------------------------------------------
def calculer_pourcent_et_niveau(resultat):
    """Calcule le % MT/FIN en Python, a partir de la forme, pas avec le modele.
    C'est ca qui permet le tri SUR / PRUDENT / OBSERVATION."""
    forme_a = str(resultat.get("forme_a", "-"))
    forme_b = str(resultat.get("forme_b", "-"))
    buteur_a = str(resultat.get("buteur_a", "-"))
    buteur_b = str(resultat.get("buteur_b", "-"))
    buts_2e = str(resultat.get("buts_2e_mt", "-"))

    # Base retournement : 22% - c'est le niveau de depart pour un V1/V2 ou V2/V1
    score = 22

    # Forme : si A fort (3V+ sur 5) -> +8, si B fort -> +8
    if "3V" in forme_a or "4V" in forme_a or "5V" in forme_a:
        score += 8
    if "3V" in forme_b or "4V" in forme_b or "5V" in forme_b:
        score += 8
    # Forme faible : -5
    if "0V" in forme_a or "1V" in forme_a:
        score -= 5
    if "0V" in forme_b or "1V" in forme_b:
        score -= 5

    # Buteurs presents : +4 chacun, sinon 0, jamais invente
    if buteur_a != "-" and len(buteur_a) > 2:
        score += 4
    if buteur_b != "-" and len(buteur_b) > 2:
        score += 4

    # Buts 2e MT : si on a des infos 2e MT, +4
    if buts_2e != "-" and len(buts_2e) > 3:
        score += 4

    # On bloque entre 15% et 55% pour ne jamais dire n'importe quoi
    if score < 15:
        score = 15
    if score > 55:
        score = 55

    # Niveau selon TON choix 30% a 50%+
    if score >= 40:
        niveau = "SUR"
    elif score >= 30:
        niveau = "PRUDENT"
    elif score >= 20:
        niveau = "OBSERVATION"
    else:
        niveau = "JETER"

    resultat["pourcent"] = float(score)
    resultat["prob"] = float(score)
    resultat["confiance"] = float(score)
    resultat["niveau"] = niveau
    return resultat

# ------------------------------------------------------
# 4. ANALYSER UN MATCH - 7 BLOCS + 10 QUESTIONS
# ------------------------------------------------------
def analyser_un_match(A, B, infos=None, source="MT-SNG"):
    """Methode principale, en 6 etapes, comme V8.1. A = Domicile, B = Exterieur, on ne les inverse jamais."""
    infos = infos or {}
    print(f"[mt_sng] Plan : 1. Forme A et B, 2. Buteurs, 3. 2e MT", flush=True)
    saison = infos.get("saison", "2026-2027")
    bloc_a_5 = _tavily_search(f"{A} 5 derniers matchs resultats saison {saison}", "month")
    bloc_b_5 = _tavily_search(f"{B} 5 derniers matchs resultats saison {saison}", "month")
    bloc_prochain = _tavily_search(f"{A} vs {B} prochain match date heure", "week")
    bloc_buteur_a = _tavily_search(f"{A} buteur effectif actuel", "week")
    bloc_buteur_b = _tavily_search(f"{B} buteur effectif actuel", "week")
    bloc_h2h = _tavily_search(f"{A} vs {B} face a face historique", "month")
    bloc_2e_mt = _tavily_search(f"{A} {B} buts 2eme mi-temps 2e MT", "month")

    prompt = f"""Tu es MT-SNG, tres serieux, tu n'inventes rien. Si tu ne trouves pas une info, tu mets -, tu n'inventes pas.
Match : {A} (Domicile, A) vs {B} (Exterieur, B), saison {saison}
BLOC A 5 : {bloc_a_5[:1200]}
BLOC B 5 : {bloc_b_5[:1200]}
BLOC PROCHAIN : {bloc_prochain[:800]}
BLOC BUTEUR A : {bloc_buteur_a[:800]}
BLOC BUTEUR B : {bloc_buteur_b[:800]}
BLOC H2H : {bloc_h2h[:800]}
BLOC 2E MT : {bloc_2e_mt[:1200]}
Reponds en 10 lignes, exactement comme ca :
1. FORME_A : 4V-1D, jamais 4-3-3, ou -
2. FORME_B : 4V-1D, jamais 4-3-3, ou -
3. BUTEUR_A : Nom, club = {A} seulement, ou -
4. BUTEUR_B : Nom, club = {B} seulement, ou -
5. BLESSES_A : Nom, club = {A} seulement, ou -
6. BLESSES_B : Nom, club = {B} seulement, ou -
7. DATE_HEURE : Date + Heure prochain match, avec {A} ET {B}, ou -
8. H2H : Dernier face-a-face, ou -
9. ENTRAINEUR : Nom entraineur {A} + caractere, ex : Change tout a la MT, agressif, ou -
10. BUTS_2E_MT : Buts marques / encaisses en 2e MT pour {A} et {B}, sur 5 derniers, ou -
"""

    reponse = appeler_llama(prompt)
    if not reponse:
        # CORRECTION : si le modele ne repond pas, on ne met plus 50% au hasard
        # On met 15% = JETER, pour ne pas envoyer un faux coupon
        resultat_vide = {
            "domicile": A, "exterieur": B, "profil": "V1/2X", "raison": "Forme",
            "confiance": 15.0, "pourcent": 15.0, "prob": 15.0, "niveau": "JETER",
            "forme_a": "-", "forme_b": "-", "buteur_a": "-", "buteur_b": "-",
            "date_heure": "-", "h2h": "-", "entraineur": "-", "buts_2e_mt": "-",
        }
        return resultat_vide

    resultat = {"domicile": A, "exterieur": B, "profil": "V1/2X", "raison": "Forme"}
    for ligne in str(reponse).split("\n"):
        ligne = ligne.strip()
        if "FORME_A" in ligne:
            resultat["forme_a"] = ligne.split(":", 1)[-1].strip()[:20]
        if "FORME_B" in ligne:
            resultat["forme_b"] = ligne.split(":", 1)[-1].strip()[:20]
        if "BUTEUR_A" in ligne:
            resultat["buteur_a"] = ligne.split(":", 1)[-1].strip()[:30]
        if "BUTEUR_B" in ligne:
            resultat["buteur_b"] = ligne.split(":", 1)[-1].strip()[:30]
        if "BLESSES_A" in ligne:
            resultat["blesses_a"] = ligne.split(":", 1)[-1].strip()[:30]
        if "BLESSES_B" in ligne:
            resultat["blesses_b"] = ligne.split(":", 1)[-1].strip()[:30]
        if "DATE_HEURE" in ligne:
            resultat["date_heure"] = ligne.split(":", 1)[-1].strip()[:40]
        if "H2H" in ligne:
            resultat["h2h"] = ligne.split(":", 1)[-1].strip()[:40]
        if "ENTRAINEUR" in ligne:
            resultat["entraineur"] = ligne.split(":", 1)[-1].strip()[:50]
        if "BUTS_2E_MT" in ligne:
            resultat["buts_2e_mt"] = ligne.split(":", 1)[-1].strip()[:50]

    resultat = corriger_en_python(resultat, A, B)
    # CORRECTION : calcul % en Python, pas avec le modele
    resultat = calculer_pourcent_et_niveau(resultat)
    try:
        from database import enregistrer_prediction
        enregistrer_prediction(resultat)
    except Exception:
        pass
    return resultat

# ------------------------------------------------------
# 5. CORRECTION PYTHON, PAS 8B
# ------------------------------------------------------
def corriger_en_python(resultat, A, B):
    """Si le modele a mis une formation comme forme, on corrige en -."""
    for cle in ["forme_a", "forme_b"]:
        val = str(resultat.get(cle, "")).strip()
        if "-" in val and len(val) <= 7 and "V" not in val and "D" not in val and "N" not in val:
            resultat[cle] = "-"
    buteur_a = str(resultat.get("buteur_a", ""))
    buteur_b = str(resultat.get("buteur_b", ""))
    if A and A.lower() in buteur_b.lower() and B.lower() not in buteur_b.lower():
        resultat["buteur_b"] = "-"
    if buteur_a and buteur_a != "-" and buteur_a.lower() in str(resultat.get("blesses_a", "")).lower():
        resultat["blesses_a"] = "-"
    for cle in ["forme_a", "forme_b", "buteur_a", "buteur_b", "entraineur", "buts_2e_mt"]:
        if not resultat.get(cle):
            resultat[cle] = "-"
    return resultat
