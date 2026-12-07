# ======================================================
# mt_sng_llm.py - MT-SNG - 246 lignes
# Role : Le cerveau qui cherche, comme kittra_llm V8.1
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX :
# 1. 1 ou 2 matchs c'est bon, on ne force pas a 3
# 2. 7 blocs : 6 blocs + 1 bloc 2e MT
# 3. 10 questions : entraineur + caractere + buts 2e MT
# 4. Tavily = son Google, il ameliore sa connaissance
# 5. Il n'invente rien, s'il ne trouve pas, il met -
# 6. Correction Python, pas 2eme appel 8b
# ======================================================
# Sommaire :
# 1. Config - Cles Render, 8b
# 2. appeler_llama - Il parle au 8b
# 3. _tavily_search - Son Google
# 4. analyser_un_match - 7 blocs + 10 questions
# 5. Correction Python
# 6. Enregistrer pour apprendre
# ======================================================
import os
import json

# ------------------------------------------------------
# 1. CONFIG - CLES RENDER, JAMAIS EN DUR
# ------------------------------------------------------
# Cles dans Render, pas en dur dans le code
BRAIN_API_KEY = os.getenv("BRAIN_API_KEY", "").strip()
BRAIN_API_URL = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions").strip()
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "").strip()
# Vrai nom du 8b, TON nom, tu l'as donne
BRAIN_MODEL_PETIT = "meta-llama/llama-3.1-8b-instant"
MODELE_8B = BRAIN_MODEL_PETIT
# Temperature 0.1 = tres serieux, il n'invente pas
TEMPERATURE = 0.1

def get_config():
    """Verifie si les cles existent, sinon il dit Manquant."""
    if not BRAIN_API_KEY:
        return {"ok": False, "msg": "BRAIN_API_KEY Manquant sur Render"}
    if not TAVILY_API_KEY:
        return {"ok": True, "msg": "TAVILY manquant, on continue sans Tavily"}
    return {"ok": True, "msg": "OK"}

# ------------------------------------------------------
# 2. APPELER LLAMA - IL PARLE AU 8B
# ------------------------------------------------------
def appeler_llama(prompt):
    """
    Parle au 8b, temperature 0.1, tres serieux.
    Si pas de cle, il renvoie vide, il n'invente pas.
    """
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
        print(f"[mt_sng_llm] Erreur 8b : {e}", flush=True)
        return ""

# ------------------------------------------------------
# 3. TAVILY - SON GOOGLE
# ------------------------------------------------------
def _tavily_search(query, time_range="month"):
    """
    C'est son Google, il cherche les infos actuelles.
    time_range = month pour la forme, week pour buteurs, day pour live
    Il prend 5 resultats, il coupe a 5000 caracteres.
    """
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
        print(f"[mt_sng_llm] Erreur Tavily : {e}", flush=True)
        return ""

# ------------------------------------------------------
# 4. ANALYSER UN MATCH - 7 BLOCS + 10 QUESTIONS
# ------------------------------------------------------
def analyser_un_match(A, B, infos=None, source="MT-SNG"):
    """
    Methode principale, en 6 etapes, comme V8.1.
    A = Domicile, B = Exterieur, on ne les inverse jamais.
    """
    infos = infos or {}
    # Etape A - Planificateur, 3 lignes, avant de chercher
    print(f"[mt_sng_llm] Plan : 1. Forme A et B, 2. Buteurs, 3. 2e MT", flush=True)
    saison = infos.get("saison", "2026-2027")
    # Etape B - Tavily, 7 blocs separes, pour ne jamais melanger A et B
    # Si tu melanges A et B, le 8b dit Gouiri = Nice, comme avant
    bloc_a_5 = _tavily_search(f"{A} 5 derniers matchs resultats saison {saison}", "month")
    bloc_b_5 = _tavily_search(f"{B} 5 derniers matchs resultats saison {saison}", "month")
    bloc_prochain = _tavily_search(f"{A} vs {B} prochain match date heure", "week")
    bloc_buteur_a = _tavily_search(f"{A} buteur effectif actuel", "week")
    bloc_buteur_b = _tavily_search(f"{B} buteur effectif actuel", "week")
    bloc_h2h = _tavily_search(f"{A} vs {B} face a face historique", "month")
    # 7eme bloc, TON ajout pour MT-SNG, le plus important
    bloc_2e_mt = _tavily_search(f"{A} {B} buts 2eme mi-temps 2e MT", "month")
    # Etape C - Prompt 10 questions, pas 30, sinon il invente
    prompt = f"""Tu es MT-SNG, tres serieux, tu n'inventes rien.
Si tu ne trouves pas une info, tu mets -, tu n'inventes pas.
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
    # On appelle le 8b, une seule fois
    reponse = appeler_llama(prompt)
    if not reponse:
        # Pas de 8b, on renvoie les blocs bruts, on n'invente pas
        return {
            "domicile": A, "exterieur": B, "profil": "V1/2X",
            "raison": "Forme", "confiance": 50.0,
            "forme_a": "-", "forme_b": "-", "buteur_a": "-",
            "buteur_b": "-", "date_heure": "-", "h2h": "-",
            "entraineur": "-", "buts_2e_mt": "-",
        }
    # Etape D - Regles Anti-Piege, comme V8.1
    # On parse la reponse du 8b, ligne par ligne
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
    # Etape E - Correction Python, pas 2eme appel 8b
    resultat = corriger_en_python(resultat, A, B)
    # Etape F - Enregistrer pour apprendre
    try:
        from mt_sng_apprentissage import enregistrer_prediction
        enregistrer_prediction(resultat)
    except Exception:
        pass
    return resultat

# ------------------------------------------------------
# 5. CORRECTION PYTHON, PAS 8B
# ------------------------------------------------------
def corriger_en_python(resultat, A, B):
    """
    Si le 8b a mis une formation comme forme, on corrige en -.
    Si il a mis Konate pour Real, on l'enleve.
    On ne fait pas un 2eme appel 8b, sinon ...suite tronquee.
    """
    # Regle 4 : Forme = Resultats, pas Formation
    # Si FORME_A contient 4-3-3, 4-2-3-1, 3-5-2, c'est une formation, pas une forme
    for cle in ["forme_a", "forme_b"]:
        val = str(resultat.get(cle, "")).strip()
        if "-" in val and len(val) <= 7 and "V" not in val and "D" not in val and "N" not in val:
            # Exemple : 4-3-3, c'est une formation, on met -
            resultat[cle] = "-"
    # Regle 6 : Club Strict
    # Si buteur B contient le nom de A, c'est un melange, on met -
    buteur_a = str(resultat.get("buteur_a", ""))
    buteur_b = str(resultat.get("buteur_b", ""))
    if A and A.lower() in buteur_b.lower() and B.lower() not in buteur_b.lower():
        # Buteur B ne peut pas etre du club A
        resultat["buteur_b"] = "-"
    # Regle 7 : Coherence, si buteur joue, il n'est pas dans blesses
    if buteur_a and buteur_a != "-" and buteur_a.lower() in str(resultat.get("blesses_a", "")).lower():
        resultat["blesses_a"] = "-"
    # Regle 5 : Pas de score invente, on ne verifie pas ici, on fait confiance aux blocs
    # Si une info est vide, on met -, on n'invente pas, TES choix Idee 5
    for cle in ["forme_a", "forme_b", "buteur_a", "buteur_b", "entraineur", "buts_2e_mt"]:
        if not resultat.get(cle):
            resultat[cle] = "-"
    return resultat
