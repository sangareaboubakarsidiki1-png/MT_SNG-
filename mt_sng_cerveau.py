# mt_sng.py - MT-SNG - LLM 7 blocs + 10 questions
# SUR 40%+ / PRUDENT 30-39% / OBSERVATION 20-29% en silence
import os, json
BRAIN_API_KEY = os.getenv("BRAIN_API_KEY", "").strip()
BRAIN_API_URL = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions").strip()
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "").strip()
MODELE_8B = "openai/gpt-oss-20b"  # llama-3.1-8b-instant est mort
TEMPERATURE = 0.1

def get_config():
    if not BRAIN_API_KEY: return {"ok": False, "msg": "BRAIN_API_KEY Manquant"}
    if not TAVILY_API_KEY: return {"ok": True, "msg": "TAVILY manquant, on continue sans"}
    return {"ok": True, "msg": "OK"}

def appeler_llama(prompt):
    if not BRAIN_API_KEY: return ""
    try:
        import urllib.request
        data = json.dumps({"model": MODELE_8B, "messages": [{"role": "user", "content": prompt}], "temperature": TEMPERATURE, "max_tokens": 1200}).encode("utf-8")
        req = urllib.request.Request(BRAIN_API_URL, data=data, headers={"Authorization": f"Bearer {BRAIN_API_KEY}", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            resp = json.loads(r.read().decode("utf-8"))
            choix = resp.get("choices", [])
            if not choix: return ""
            return choix[0].get("message", {}).get("content", "")
    except Exception as e:
        print(f"[mt_sng] Erreur modele : {e}", flush=True)
        return ""

def _tavily_search(query, time_range="month"):
    if not TAVILY_API_KEY: return ""
    try:
        import urllib.request
        data = json.dumps({"api_key": TAVILY_API_KEY, "query": query, "search_depth": "basic", "time_range": time_range, "max_results": 5}).encode("utf-8")
        req = urllib.request.Request("https://api.tavily.com/search", data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            resp = json.loads(r.read().decode("utf-8"))
            textes = [str(res.get("content", "")) for res in resp.get("results", [])[:5]]
            return "\n".join(textes)[:5000]
    except Exception as e:
        print(f"[mt_sng] Erreur Tavily : {e}", flush=True)
        return ""

def calculer_pourcent_et_niveau(resultat):
    forme_a = str(resultat.get("forme_a", "-")); forme_b = str(resultat.get("forme_b", "-"))
    buteur_a = str(resultat.get("buteur_a", "-")); buteur_b = str(resultat.get("buteur_b", "-"))
    buts_2e = str(resultat.get("buts_2e_mt", "-"))
    score = 22
    if "3V" in forme_a or "4V" in forme_a or "5V" in forme_a: score += 8
    if "3V" in forme_b or "4V" in forme_b or "5V" in forme_b: score += 8
    if "0V" in forme_a or "1V" in forme_a: score -= 5
    if "0V" in forme_b or "1V" in forme_b: score -= 5
    if buteur_a != "-" and len(buteur_a) > 2: score += 4
    if buteur_b != "-" and len(buteur_b) > 2: score += 4
    if buts_2e != "-" and len(buts_2e) > 3: score += 4
    score = max(15, min(55, score))
    if score >= 40: niveau = "SUR"
    elif score >= 30: niveau = "PRUDENT"
    elif score >= 20: niveau = "OBSERVATION"
    else: niveau = "JETER"
    resultat["pourcent"] = float(score); resultat["prob"] = float(score); resultat["confiance"] = float(score); resultat["niveau"] = niveau
    return resultat

def analyser_un_match(A, B, infos=None, source="MT-SNG"):
    infos = infos or {}
    saison = infos.get("saison", "2026-2027")
    bloc_a_5 = _tavily_search(f"{A} 5 derniers matchs resultats saison {saison}", "month")
    bloc_b_5 = _tavily_search(f"{B} 5 derniers matchs resultats saison {saison}", "month")
    bloc_prochain = _tavily_search(f"{A} vs {B} prochain match date heure",
