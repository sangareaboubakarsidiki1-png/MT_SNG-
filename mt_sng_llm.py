# mt_sng_llm.py - MT-SNG - Enrichissement LLM des 2 coupons finaux seulement
import os, json, re, urllib.request

BRAIN_API_KEY = os.getenv("BRAIN_API_KEY", "").strip()
BRAIN_API_URL = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions").strip()
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "").strip()
MODELE = os.getenv("BRAIN_MODEL", "openai/gpt-oss-20b").strip()

def get_config():
    if not BRAIN_API_KEY:
        return {"ok": False, "msg": "BRAIN_API_KEY manquant sur Render"}
    return {"ok": True, "msg": "OK" if TAVILY_API_KEY else "TAVILY manquant, plan B ddgs"}

def _ddgs(query):
    try:
        from ddgs import DDGS
        resultats = DDGS().text(query, max_results=3)
        textes = [str(r.get("body", "")) for r in (resultats or [])]
        textes = [t for t in textes if t]
        if textes:
            print("[mt_sng_llm] ddgs OK", flush=True)
            return "\n".join(textes)[:3000]
    except Exception as e:
        print(f"[mt_sng_llm] ddgs bug : {e}", flush=True)
    return ""

def _tavily(query):
    if TAVILY_API_KEY:
        try:
            data = json.dumps({"api_key": TAVILY_API_KEY, "query": query, "search_depth": "basic", "time_range": "week", "max_results": 3}).encode("utf-8")
            req = urllib.request.Request("https://api.tavily.com/search", data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as r:
                resp = json.loads(r.read().decode("utf-8"))
            texte = "\n".join(str(x.get("content", "")) for x in resp.get("results", []))[:3000]
            if texte.strip():
                print(f"[mt_sng_llm] Tavily OK {len(texte)} caracteres : {query}", flush=True)
                return texte
            print("[mt_sng_llm] Tavily vide, plan B ddgs", flush=True)
        except Exception as e:
            print(f"[mt_sng_llm] Tavily bug : {e}, plan B ddgs", flush=True)
    return _ddgs(query)

def _appeler_modele(prompt):
    if not BRAIN_API_KEY:
        return ""
    try:
        data = json.dumps({"model": MODELE, "messages": [{"role": "user", "content": prompt}], "temperature": 0.1, "max_tokens": 1500, "reasoning": {"exclude": True}}).encode("utf-8")
        req = urllib.request.Request(BRAIN_API_URL, data=data, headers={
            "Authorization": f"Bearer {BRAIN_API_KEY}",
            "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            resp = json.loads(r.read().decode("utf-8"))
        choix = resp.get("choices", [])
        if not choix:
            return ""
        msg = choix[0].get("message", {})
        return msg.get("content") or msg.get("reasoning") or ""
    except Exception as e:
        print(f"[mt_sng_llm] Modele bug : {e}", flush=True)
    return ""

def _victoires(forme):
    m = re.search(r"(\d+)\s*V", str(forme or "").upper())
    return int(m.group(1)) if m else None

def _forme_valide(forme):
    f = str(forme or "").upper().strip()
    f = f.replace("W", "V").replace("G", "V")
    f = f.replace("L", "D").replace("P", "D")
    m = re.fullmatch(r"\s*(\d+)\s*V\s*-\s*(\d+)\s*[NDE]\s*-\s*(\d+)\s*D\s*", f)
    if not m:
        return "-"
    v, n, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if v + n + d not in (5, 10):
        print(f"[mt_sng_llm] Forme rejetee : {forme}", flush=True)
        return "-"
    return f"{v}V-{n}N-{d}D"

def enrichir_coupon(coupon):
    """Ajoute forme/blesses/entraineur, ajuste l'indice de -5 a +5. Ne casse jamais le coupon."""
    A, B = coupon.get("domicile", ""), coupon.get("exterieur", "")
    if not BRAIN_API_KEY or not A or not B:
        print("[mt_sng_llm] Pas de BRAIN_API_KEY, coupon sans LLM", flush=True)
        return coupon
    try:
        bloc1 = _tavily(f"{A} vs {B} team news injuries predicted lineup")
        bloc2 = _tavily(f"{A} {B} last 5 results form second half goals manager")
        print(f"[mt_sng_llm] Debug {A} vs {B} : bloc1 {len(bloc1)} car, bloc2 {len(bloc2)} car", flush=True)
        print(f"[mt_sng_llm] Debug debut bloc1 : {bloc1[:300]}", flush=True)
        if not bloc1 and not bloc2:
            print("[mt_sng_llm] Aucune info recherche, coupon inchange", flush=True)
            return coupon
        prompt = f"""Tu es MT-SNG, tres serieux, tu n'inventes rien. Si tu ne trouves pas, mets -.
Les INFOS peuvent etre en anglais, espagnol, portugais, francais ou autre langue : traduis-les mentalement, extrais les noms et les chiffres quelle que soit la langue, reponds toujours dans le format demande. Ne mets - que si l'info est vraiment absente, jamais a cause de la langue.
Blesses = injured, lesionados, lesoes, absents, suspendus. Forme = W-D-L, G-E-P ou V-N-D, convertis toujours en V-N-D.
Match trouve par MT-SNG : {A} (Domicile) vs {B} (Exterieur)
Calculs deja faits par MT-SNG :
- Profil choisi : {coupon.get('profil','-')}
- Indice calcule : {coupon.get('score_final', coupon.get('pourcent','-'))}%
- Probabilites : V1 {coupon.get('v1','-')} - N {coupon.get('n','-')} - V2 {coupon.get('v2','-')}
- Raison du calcul : {coupon.get('raison','-')}
- Donnees reelles utilisees : {coupon.get('donnees_ok','-')}
INFOS RECHERCHE 1 : {bloc1[:1800]}
INFOS RECHERCHE 2 : {bloc2[:1800]}
Analyse ce match precis : les infos recherche confirment-elles le profil et l'indice calcules, ou les contredisent-elles ?
Reponds en 8 lignes exactement, sans raisonnement avant :
FORME_A : forme sur les 5 derniers matchs seulement, total 5, ex 3V-1N-1D ou -
FORME_B : forme sur les 5 derniers matchs seulement, total 5, ex 3V-1N-1D ou -
BLESSES_A : noms ou -
BLESSES_B : noms ou -
ENTRAINEUR : entraineur de {A} et son caractere a la mi-temps ou -
BUTS_2E_MT : buts 2e MT de {A} et {B} ou -
ANALYSE : en 1 phrase, les infos confirment ou contredisent le profil {coupon.get('profil','-')}, pourquoi
VERDICT : CONFIRME ou DOUTE ou CONTREDIT"""
        reponse = _appeler_modele(prompt)
        print(f"[mt_sng_llm] Debug reponse modele : {str(reponse)[:500]}", flush=True)
        if "FORME_A" in str(reponse):
            reponse = str(reponse)[str(reponse).index("FORME_A"):]
        if not reponse:
            print("[mt_sng_llm] Modele reponse vide, coupon inchange", flush=True)
            return coupon
        infos = {}
        for ligne in str(reponse).split("\n"):
            if ":" in ligne:
                cle, val = ligne.split(":", 1)
                infos[cle.strip().upper().lstrip("0123456789. ")] = val.strip()[:120]
        for cle in ("FORME_A", "FORME_B", "BLESSES_A", "BLESSES_B", "ENTRAINEUR", "BUTS_2E_MT", "ANALYSE", "VERDICT"):
            coupon[cle.lower()] = infos.get(cle, "-") or "-"
        coupon["forme_a"] = _forme_valide(coupon["forme_a"])
        coupon["forme_b"] = _forme_valide(coupon["forme_b"])
        ajustement = 0
        va, vb = _victoires(coupon["forme_a"]), _victoires(coupon["forme_b"])
        if va is not None and vb is not None:
            ajustement += max(-4, min(4, va - vb))
        if coupon["buts_2e_mt"] != "-":
            ajustement += 1
        if coupon["blesses_a"] != "-" and coupon["blesses_b"] == "-":
            ajustement -= 1
        if coupon["blesses_b"] != "-" and coupon["blesses_a"] == "-":
            ajustement += 1
        if str(coupon.get("verdict", "")).upper().startswith("CONTREDIT"):
            ajustement -= 2
        ajustement = max(-5, min(5, ajustement))
        ancien = float(coupon.get("score_final", coupon.get("pourcent", 0)) or 0)
        nouveau = round(max(15.0, min(55.0, ancien + ajustement)), 1)
        coupon["score_final"] = nouveau
        coupon["pourcent"] = nouveau
        coupon["confiance"] = nouveau
        coupon["raison"] = (f"{coupon.get('raison','')} | LLM forme {coupon['forme_a']} vs "
            f"{coupon['forme_b']}, blesses {coupon['blesses_a']} / {coupon['blesses_b']}, "
            f"ajustement {ajustement:+d} | {coupon.get('verdict','-')} : {coupon.get('analyse','-')}")
        if nouveau >= 40 and coupon.get("donnees_ok"):
            coupon["niveau"] = "SUR"
            coupon["niveau_detail"] = "SUR - Avec donnees + LLM - Mise normale"
        elif nouveau >= 30:
            coupon["niveau"] = "PRUDENT"
            coupon["niveau_detail"] = "PRUDENT - Mise / 2"
        else:
            coupon["niveau"] = "OBSERVATION"
            coupon["niveau_detail"] = "OBSERVATION - Indice baisse par le LLM, joue tres petit ou pas"
        print(f"[mt_sng_llm] {A} vs {B} : {ancien}% -> {nouveau}% ({ajustement:+d})", flush=True)
    except Exception as e:
        print(f"[mt_sng_llm] Enrichissement bug {A} vs {B} : {e}", flush=True)
    return coupon

def enrichir_coupons(coupons):
    return [enrichir_coupon(c) for c in (coupons or [])[:2]]￼Enter
