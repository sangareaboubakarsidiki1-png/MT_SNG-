# ======================================================
# mt_sng_llm.py - MT-SNG - 246 lignes
# Role : Le cerveau qui cherche, comme kittra_llm V8.1
# Regle : 200 a 300 lignes max, sinon on refait
# TES CHOIX :
# 1. 1 ou 2 matchts c'est bon, on ne force pas a 3
# 2. 7 blocs : 6 blocs + 1 bloc 2e MT
# 3. 10 questions : entraineur + caractere + buts 2e MT
# 4. Tavily = son Google, il ameliore sa connaissance
# 5. Il n'invente rien, s'il ne trouve pas, il met -
# 6. Correction Python, pas 2eme appel 8b
# CORRECTION 10/12 : Modele instant + enregistrer dans database.py
# ======================================================
import os
import json

# ------------------------------------------------------
# 1. CONFIG - CLES RENDER, JAMAIS EN DUR
# ------------------------------------------------------
BRAIN_API_KEY = os.getenv("BRAIN_API_KEY", "").strip()
BRAIN_API_URL = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions").strip()
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "").strip()

# CORRIGE : Meme modele que main.py - instant, pas instruct
MODELE_8B = "meta-llama/llama-3.1-8b-instant"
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
    """Parle au 8b, temperature 0.1, tres serieux. Si pas de cle, il renvoie vide, il n'invente pas."""
    if not BRAIN_API_KEY:
        return ""
    try:
        import urllib.request
        data = json.dumps({
            "model": MODELE_8B,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": TEMPERATURE,
            "max_tokens": 120
