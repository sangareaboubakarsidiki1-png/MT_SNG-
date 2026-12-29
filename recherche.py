# recherche.py - MT-SNG - Tavily + DuckDuckGo + RSS lies
import os, time

MOTS_CLES = ["bless","absent","suspendu","forfait","incertain","buteur","gardien","composition","titulaire","forme","victoire","defaite","défaite","fatigue","repos","mi-temps","domicile","exterieur","extérieur"]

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
    urls = [
        "https://feeds.bbci.co.uk/sport/football/rss.xml",
        "https://www.france24.com/fr/sports/rss",
        "https://www.rfi.fr/fr/sports/rss",
    ]
    try:
        import feedparser
        for url in urls:
            try:
                flux = feedparser.parse(url)
                for e in flux.entries[:30]:
                    txt = f"{getattr(e,'title','')}. {getattr(e,'summary','')}"
                    if domicile.lower() in txt.lower() or exterieur.lower() in txt.lower():
                        textes.append(txt)
            except Exception:
                continue
    except Exception as e:
        print(f"[recherche] RSS bug : {e}", flush=True)
    return textes

def chercher_infos_match(domicile, exterieur):
    requete = f"{domicile} vs {exterieur} blessures absents forme composition"
    textes = _tavily(requete) + _duckduckgo(requete) + _rss(domicile, exterieur)
    # anti-doublons
    vus, propres = set(), []
    for t in textes:
        cle = t[:120].lower()
        if cle not in vus:
            vus.add(cle); propres.append(t)
    time.sleep(2)  # anti-blocus DuckDuckGo
    return "\n".join(propres)

def trier_infos(texte_brut, domicile, exterieur, max_phrases=30):
    if not texte_brut:
        return ""
    gardees, vues = [], set()
    for phrase in texte_brut.replace("\n", ". ").split(". "):
        p, p_min = phrase.strip(), phrase.strip().lower()
        if len(p) < 25 or p_min in vues:
            continue
        if (domicile.lower() in p_min or exterieur.lower() in p_min) and any(m in p_min for m in MOTS_CLES):
            gardees.append(p); vues.add(p_min)
        if len(gardees) >= max_phrases:
            break
    return ". ".join(gardees) + "." if gardees else ""

def extraire_infos(texte_trie, domicile, exterieur):
    """Transforme le texte trie en infos essentielles pour analyzer.py.
    Si on ne sait pas, on met None, on n'invente pas."""
    t = (texte_trie or "").lower()
    dom, ext = domicile.lower(), exterieur.lower()
    def absent(equipe, mot):
        # ex: "psg ... buteur ... absent" dans la meme phrase
        for phrase in t.split(". "):
            if equipe in phrase and mot in phrase and any(x in phrase for x in ["absent","bless","forfait","suspendu"]):
                return False
        return None
    return {
        "texte_donnees": texte_trie,
        "buteur_domicile_present": absent(dom, "buteur"),
        "buteur_exterieur_present": absent(ext, "buteur"),
        "gardien_domicile_present": absent(dom, "gardien"),
        "gardien_exterieur_present": absent(ext, "gardien"),
        "fatigue_domicile": True if dom in t and "fatigue" in t else None,
        "fatigue_exterieur": True if ext in t and "fatigue" in t else None,
    }
