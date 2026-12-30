# recherche.py - MT-SNG - Tavily + DuckDuckGo + RSS lies
import os, time, re, unicodedata

MOTS_CLES = ["bless", "absent", "suspendu", "forfait", "incertain", "buteur",
             "gardien", "composition", "titulaire", "forme", "victoire",
             "defaite", "fatigue", "repos", "mi-temps", "domicile", "exterieur",
             "retour", "doute", "reserve", "rotation", "enchainement"]
MOTS_VIDES = {"fc", "cf", "sc", "ac", "as", "rc", "cd", "ud", "sd", "de", "la",
              "le", "les", "du", "des", "the", "club", "football", "real"}

def _norm(texte):
    texte = unicodedata.normalize("NFKD", str(texte or "").lower())
    return "".join(c for c in texte if not unicodedata.combining(c))

def _mots_equipe(nom):
    mots = [m for m in re.split(r"[^a-z0-9]+", _norm(nom)) if len(m) >= 3 and m not in MOTS_VIDES]
    return mots or [_norm(nom)]

def _parle_de(phrase_norm, nom):
    return any(m in phrase_norm for m in _mots_equipe(nom))

def _tavily(requete):
    try:
        from tavily import TavilyClient
        cle = os.getenv("TAVILY_API_KEY", "").strip()
        if not cle:
            return []
        res = TavilyClient(api_key=cle).search(query=requete, max_results=3)
        return [f"{r.get('title','')}. {r.get('content','')}" for r in res.get("results", [])]
    except Exception as e:
        print(f"[recherche] Tavily bug/quota : {e}", flush=True)
        return []

def _duckduckgo(requete):
    try:
        from ddgs import DDGS
        return [f"{r.get('title','')}. {r.get('body','')}" for r in DDGS().text(requete, max_results=3)]
    except Exception as e:
        print(f"[recherche] DuckDuckGo bug/blocus : {e}", flush=True)
        return []

def _rss(domicile, exterieur):
    textes = []
    urls = ["https://feeds.bbci.co.uk/sport/football/rss.xml",
            "https://www.france24.com/fr/sports/rss",
            "https://www.rfi.fr/fr/sports/rss"]
    try:
        import feedparser
        for url in urls:
            try:
                flux = feedparser.parse(url)
                for e in flux.entries[:30]:
                    txt = f"{getattr(e,'title','')}. {getattr(e,'summary','')}"
                    if _parle_de(_norm(txt), domicile) or _parle_de(_norm(txt), exterieur):
                        textes.append(txt)
            except Exception:
                continue
    except Exception as e:
        print(f"[recherche] RSS bug : {e}", flush=True)
    return textes

def chercher_infos_match(domicile, exterieur):
    requete = f"{domicile} vs {exterieur} blessures absents forme composition"
    textes = _tavily(requete) + _duckduckgo(requete) + _rss(domicile, exterieur)
    vus, propres = set(), []
    for t in textes:
        cle = _norm(t)[:120]
        if t and cle not in vus:
            vus.add(cle)
            propres.append(t)
    time.sleep(1)
    return "\n".join(propres)

def trier_infos(texte_brut, domicile, exterieur, max_phrases=30):
    if not texte_brut:
        return ""
    gardees, vues = [], set()
    for phrase in re.split(r"(?<=[.!?])\s+|\n+", texte_brut):
        p = phrase.strip()
        p_norm = _norm(p)
        if len(p) < 25 or p_norm in vues:
            continue
        parle = _parle_de(p_norm, domicile) or _parle_de(p_norm, exterieur)
        if parle and any(m in p_norm for m in MOTS_CLES):
            gardees.append(p)
            vues.add(p_norm)
        if len(gardees) >= max_phrases:
            break
    return ". ".join(gardees) + "." if gardees else ""

def extraire_infos(texte_trie, domicile, exterieur):
    """Si on ne sait pas, None. On n'invente pas."""
    phrases = [_norm(p) for p in re.split(r"(?<=[.!?])\s+", texte_trie or "") if p.strip()]

    def absent(equipe, mot):
        for phrase in phrases:
            if _parle_de(phrase, equipe) and mot in phrase and \
               any(x in phrase for x in ["absent", "bless", "forfait", "suspendu", "incertain"]):
                return False
        return None

    def fatigue(equipe):
        for phrase in phrases:
            if _parle_de(phrase, equipe) and any(x in phrase for x in ["fatigue", "enchainement", "rotation", "repos"]):
                return True
        return None

    return {
        "texte_donnees": texte_trie,
        "buteur_domicile_present": absent(domicile, "buteur"),
        "buteur_exterieur_present": absent(exterieur, "buteur"),
        "gardien_domicile_present": absent(domicile, "gardien"),
        "gardien_exterieur_present": absent(exterieur, "gardien"),
        "fatigue_domicile": fatigue(domicile),
        "fatigue_exterieur": fatigue(exterieur),
    }
