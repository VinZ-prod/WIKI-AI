import atexit, ctypes, json, os, re, subprocess, time, webbrowser, requests
from bs4 import BeautifulSoup

KIWIX_URL = "http://127.0.0.1:8080"
OLLAMA_HOST = "http://127.0.0.1:11434"
OLLAMA_URL = f"{OLLAMA_HOST}/api/generate"
MODEL = "qwen35-9b-edu"
MAX_HISTORIQUE = 4

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA", APP_DIR), "WIKI AI")

def _trouver_zims():
    env_zim = os.environ.get("ZIM_PATH", "")
    if env_zim and os.path.exists(env_zim):
        return [env_zim]
    zims = []
    for dossier in (DATA_DIR, APP_DIR):
        if os.path.isdir(dossier):
            for fichier in sorted(os.listdir(dossier)):
                if fichier.lower().endswith(".zim"):
                    chemin = os.path.join(dossier, fichier)
                    if chemin not in zims:
                        zims.append(chemin)
    return zims

KIWIX_EXE = os.environ.get("KIWIX_EXE", os.path.join(APP_DIR, "kiwix-serve.exe"))
ZIM_PATHS = _trouver_zims()
ZIM_PATH = ZIM_PATHS[0] if ZIM_PATHS else ""
OLLAMA_EXE = os.environ.get(
    "OLLAMA_EXE",
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe"),
)

COULEUR_BLANC = 0x0007
COULEUR_JAUNE = 0x000E
COULEUR_VERT = 0x000A
_conout = None
_procs = []
_arret_deja_lance = False

def get_conout():
    global _conout
    if _conout is None:
        h = ctypes.windll.kernel32.CreateFileW("CONOUT$", 0x40000000, 2, None, 3, 0, None)
        _conout = h if h != -1 else ctypes.windll.kernel32.GetStdHandle(-11)
    return _conout

def ecrire(texte, couleur=COULEUR_BLANC, end=""):
    sortie = f"{texte}{end}"
    h = get_conout()
    try:
        ctypes.windll.kernel32.SetConsoleTextAttribute(h, couleur)
        ecrits = ctypes.c_ulong(0)
        ctypes.windll.kernel32.WriteConsoleW(h, sortie, len(sortie), ctypes.byref(ecrits), None)
        ctypes.windll.kernel32.SetConsoleTextAttribute(h, COULEUR_BLANC)
    except Exception:
        print(sortie, end="", flush=True)

def port_ouvert(url, timeout=0.6):
    try:
        requests.get(url, timeout=timeout)
        return True
    except Exception:
        return False

def lancer_cache(cmd_liste):
    no_win = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    p = subprocess.Popen(
        cmd_liste,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=no_win,
    )
    _procs.append(p)
    return p

def demarrer_services():
    if not port_ouvert(OLLAMA_HOST) and os.path.exists(OLLAMA_EXE):
        ecrire("[Ollama] Demarrage en arriere-plan...\n", COULEUR_VERT)
        lancer_cache([OLLAMA_EXE, "serve"])
        for _ in range(25):
            if port_ouvert(OLLAMA_HOST):
                break
            time.sleep(0.25)

    if not port_ouvert(KIWIX_URL) and os.path.exists(KIWIX_EXE):
        ecrire("[Kiwix] Demarrage en arriere-plan...\n", COULEUR_VERT)
        cmd = [KIWIX_EXE, "--port=8080"]
        if ZIM_PATH and bool(ZIM_PATHS):
            cmd.append(ZIM_PATH)
        lancer_cache(cmd)
        for _ in range(25):
            if port_ouvert(KIWIX_URL):
                break
            time.sleep(0.25)

def _tuer_nom_processus(nom_exe):
    no_win = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    try:
        subprocess.run(
            ["taskkill", "/IM", nom_exe, "/F", "/T"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=no_win,
        )
    except Exception:
        pass

def arreter_services():
    global _arret_deja_lance
    if _arret_deja_lance:
        return
    _arret_deja_lance = True
    no_win = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    for p in reversed(_procs):
        try:
            if p.poll() is None:
                subprocess.run(
                    ["taskkill", "/PID", str(p.pid), "/T", "/F"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=no_win,
                )
        except Exception:
            pass
    _procs.clear()
    for exe in ("kiwix-serve.exe", "llama-server.exe", "ollama.exe", "ollama app.exe"):
        _tuer_nom_processus(exe)

HANDLER_ROUTINE = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_ulong)

def _gestionnaire_console(ctrl_type):
    # 0 = CTRL_C_EVENT, 1 = CTRL_BREAK_EVENT, 2 = CTRL_CLOSE_EVENT, 5 = CTRL_LOGOFF_EVENT, 6 = CTRL_SHUTDOWN_EVENT
    if ctrl_type in (0, 1, 2, 5, 6):
        arreter_services()
        return False
    return False

_ctrl_handler_ref = HANDLER_ROUTINE(_gestionnaire_console)
try:
    ctypes.windll.kernel32.SetConsoleCtrlHandler(_ctrl_handler_ref, True)
except Exception:
    pass

atexit.register(arreter_services)

MOTS_VIDES = {"quelle","quel","quelles","quels","est","sont","la","le","les","un","une","des","du","de","d","l","et","ou","a","ont","avec","pour","sur","dans","par","qui","que","quoi","combien","comment","pourquoi","quand","son","sa","ses","leur","leurs","peux","tu","me","dire","explique","raisonne","analyse"}
derniers_liens = []
sources_disponibles = []
historique = []
mode_wiki = True

def formater_historique():
    if not historique:
        return ""
    lignes = ["HISTORIQUE DES DERNIERS ECHANGES :"]
    for idx, item in enumerate(historique[-MAX_HISTORIQUE:], 1):
        lignes.append(f"[{idx} | {item['mode']}] Question : {item['question']}\nReponse : {item['reponse'][:1200]}")
    return "\n\n".join(lignes) + "\n\n"

def afficher_aide_modes():
    ecrire(
        "Modes : 'chat'/'off'/'normal' (sans Kiwix), 'wiki'/'on' (avec Kiwix). "
        "Commandes : 'sources', 'historique', 'ouvrir 1', 'ouvrir tout', 'reset', 'exit'.\n",
        COULEUR_VERT,
    )

def afficher_sources():
    if not derniers_liens and not sources_disponibles:
        ecrire("[Aucune source Wikipedia en memoire pour le moment]\n", COULEUR_BLANC)
        return
    ecrire(f"[Sources de la derniere recherche ({len(derniers_liens)})]\n", COULEUR_VERT)
    for idx, url in enumerate(derniers_liens, 1):
        titre = sources_disponibles[idx - 1][0] if idx - 1 < len(sources_disponibles) else ""
        etiquette = f"{titre} — " if titre else ""
        ecrire(f"  [{idx}] {etiquette}{url}\n", COULEUR_JAUNE)

def afficher_historique():
    if not historique:
        ecrire("[Historique vide (0/4 echanges)]\n", COULEUR_BLANC)
        return
    ecrire(f"[Historique ({len(historique)}/{MAX_HISTORIQUE} echanges)]\n", COULEUR_VERT)
    for idx, item in enumerate(historique[-MAX_HISTORIQUE:], 1):
        extrait_rep = item["reponse"].replace("\n", " ").strip()
        if len(extrait_rep) > 140:
            extrait_rep = extrait_rep[:140] + "..."
        ecrire(f"  [{idx} | {item['mode']}] Q: {item['question']}\n", COULEUR_BLANC)
        ecrire(f"         R: {extrait_rep}\n", COULEUR_JAUNE)

def generer_mots_cles(question):
    ecrire("[1/3] Extraction des mots-cles avec Qwen...\n", COULEUR_BLANC)
    prompt_kw = (
        "Extrais uniquement 2 mots-cles principaux pour chercher dans Wikipedia en francais. "
        f"Reponds UNIQUEMENT par 2 mots separes par un espace.\nQuestion : {question}"
    )
    try:
        r = requests.post(
            OLLAMA_URL,
            json={"model": MODEL, "prompt": prompt_kw, "think": False, "stream": False},
            timeout=30,
        )
        kw = re.sub(r"[^\w\sÀ-ÿ-]", "", r.json().get("response", "").strip())
        if kw:
            return " ".join(kw.split()[:2])
    except Exception:
        pass
    mots = [m for m in re.findall(r"[a-zA-ZÀ-ÿ0-9-]+", question.lower()) if m not in MOTS_VIDES and len(m) > 2]
    return " ".join(mots[:2]) if mots else question

def _extraire_liens_kiwix(requete, max_articles=4):
    r = requests.get(f"{KIWIX_URL}/search", params={"pattern": requete}, timeout=10)
    r.raise_for_status()
    soup_search = BeautifulSoup(r.text, "html.parser")
    liens = []
    for a in soup_search.find_all("a", href=True):
        href = a["href"]
        if ("/A/" in href or "/content/" in href) and not href.startswith("http") and "search?" not in href and href not in liens:
            liens.append(href)
        if len(liens) >= max_articles:
            break
    return liens

def chercher_kiwix(question, max_articles=4):
    global derniers_liens, sources_disponibles
    sources_disponibles = []
    derniers_liens = []
    requete = generer_mots_cles(question)
    ecrire(f"[2/3] Recherche ZIM : '{requete}'...\n", COULEUR_BLANC)

    liens = []
    try:
        liens = _extraire_liens_kiwix(requete, max_articles=max_articles)
        if not liens and " " in requete:
            premier_mot = requete.split()[0]
            ecrire(f"[2/3] Repli recherche ZIM : '{premier_mot}'...\n", COULEUR_BLANC)
            liens = _extraire_liens_kiwix(premier_mot, max_articles=max_articles)
    except Exception as e:
        ecrire(f"[Erreur Kiwix : {e}]\n", COULEUR_BLANC)
        return ""

    derniers_liens = [f"{KIWIX_URL}{l}" for l in liens]
    ecrire(f"[Articles lus : {len(liens)}]\n", COULEUR_BLANC)
    if derniers_liens:
        ecrire(f"[Liens Wikipedia ({len(derniers_liens)}) - ouverture automatique...]\n", COULEUR_VERT)
        for idx, url in enumerate(derniers_liens, 1):
            ecrire(f"  [{idx}] {url}\n", COULEUR_JAUNE)
            webbrowser.open_new_tab(url)
            time.sleep(0.25)

    extraits = []
    for lien in liens:
        url_complete = f"{KIWIX_URL}{lien}"
        try:
            page = requests.get(url_complete, timeout=10)
            if page.ok:
                soup = BeautifulSoup(page.text, "html.parser")
                titre_brut = soup.title.string.strip() if soup.title and soup.title.string else lien
                titre_nettoye = re.sub(r"\s*-\s*Wikipédia.*$", "", titre_brut, flags=re.IGNORECASE).strip()
                sources_disponibles.append((titre_nettoye, titre_brut, url_complete))
                paragraphes = [p.get_text(" ", strip=True) for p in soup.find_all("p") if len(p.get_text(strip=True)) > 40]
                texte = "\n".join(paragraphes[:12])
                if texte:
                    extraits.append(f"SOURCE ({titre_nettoye}) :\n{texte[:3000]}")
        except Exception:
            pass
    return "\n\n---\n\n".join(extraits)

def poser_question_stream(question, utiliser_wiki=True):
    bloc_hist = formater_historique()
    if utiliser_wiki:
        contexte = chercher_kiwix(question)
        if not contexte.strip():
            contexte = "Aucun article Wikipedia trouve directement sur ce sujet."
        prompt = (
            "Tu es un analyste connecte a Wikipedia hors ligne. Tiens compte de l'historique si pertinent, "
            "base-toi sur les extraits, croise les infos, cite les titres des articles utilises a la fin.\n\n"
            f"{bloc_hist}EXTRAITS WIKIPEDIA :\n{contexte}\n\nQUESTION : {question}"
        )
    else:
        prompt = (
            "Reponds de facon claire et directe en francais en tenant compte de l'historique si pertinent.\n\n"
            f"{bloc_hist}QUESTION : {question}"
        )

    ecrire("[3/3] Raisonnement en cours (attente des premiers jetons)...\n", COULEUR_BLANC)
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "think": False,
        "options": {"num_ctx": 8192, "temperature": 0.4},
        "stream": True,
    }

    en_ref = False
    en_rep = False
    buffer_flux = ""
    reponse_finale = []
    marqueurs_fin_ref = ("final answer", "réponse finale", "reponse finale", "## réponse", "## reponse", "réponse :")

    with requests.post(OLLAMA_URL, json=payload, stream=True, timeout=300) as rep:
        rep.raise_for_status()
        for ligne in rep.iter_lines():
            if not ligne:
                continue
            data = json.loads(ligne.decode("utf-8"))
            t = data.get("thinking", "")
            r = data.get("response", "")

            if t and not en_rep:
                if not en_ref:
                    ecrire("\n--- RAISONNEMENT EN DIRECT ---\n\n", COULEUR_BLANC)
                    en_ref = True
                ecrire(t, COULEUR_BLANC)

            if r:
                if en_rep:
                    reponse_finale.append(r)
                    ecrire(r, COULEUR_JAUNE)
                else:
                    buffer_flux += r
                    low = buffer_flux.lower()

                    if not en_ref and ("thinking process:" in low or "1.  **analyze" in low or "analyse de la demande" in low):
                        ecrire("\n--- RAISONNEMENT EN DIRECT ---\n\n", COULEUR_BLANC)
                        en_ref = True

                    pos_fin = -1
                    for m in marqueurs_fin_ref:
                        idx = low.find(m)
                        if idx != -1 and (pos_fin == -1 or idx < pos_fin):
                            pos_fin = idx

                    if pos_fin != -1:
                        partie_ref = buffer_flux[:pos_fin]
                        if partie_ref.strip():
                            ecrire(partie_ref, COULEUR_BLANC)
                        ecrire("\n\n--- REPONSE FINALE ---\n\n", COULEUR_JAUNE)
                        en_rep = True
                        reste = buffer_flux[pos_fin:]
                        reponse_finale.append(reste)
                        ecrire(reste, COULEUR_JAUNE)
                        buffer_flux = ""
                    elif en_ref:
                        if len(buffer_flux) > 40:
                            flush_txt = buffer_flux[:-20]
                            buffer_flux = buffer_flux[-20:]
                            ecrire(flush_txt, COULEUR_BLANC)
                    else:
                        if len(buffer_flux) > 40:
                            ecrire("\n\n--- REPONSE FINALE ---\n\n", COULEUR_JAUNE)
                            en_rep = True
                            reponse_finale.append(buffer_flux)
                            ecrire(buffer_flux, COULEUR_JAUNE)
                            buffer_flux = ""

        if buffer_flux:
            if not en_rep and not en_ref:
                ecrire("\n\n--- REPONSE FINALE ---\n\n", COULEUR_JAUNE)
                en_rep = True
                reponse_finale.append(buffer_flux)
                ecrire(buffer_flux, COULEUR_JAUNE)
            elif not en_rep and en_ref:
                ecrire(buffer_flux, COULEUR_BLANC)
                ecrire("\n\n--- REPONSE FINALE ---\n\n", COULEUR_JAUNE)
                en_rep = True
                reponse_finale.append(buffer_flux)
                ecrire(buffer_flux, COULEUR_JAUNE)
            else:
                reponse_finale.append(buffer_flux)
                ecrire(buffer_flux, COULEUR_JAUNE)

    ecrire("\n\n", COULEUR_BLANC)

    texte_rep = "".join(reponse_finale).strip()
    if texte_rep:
        historique.append({
            "mode": "WIKI" if utiliser_wiki else "CHAT",
            "question": question,
            "reponse": texte_rep,
        })
        if len(historique) > MAX_HISTORIQUE:
            del historique[:-MAX_HISTORIQUE]


try:
    ctypes.windll.kernel32.SetConsoleTitleW("WIKI AI")
except Exception:
    pass
if __name__ == "__main__":
    demarrer_services()
    try:
        ecrire("=== WIKI AI - IA Locale + Raisonnement + Wikipedia FR ===\n", COULEUR_BLANC)
        afficher_aide_modes()
        while True:
            badge = "WIKI" if mode_wiki else "CHAT"
            ecrire(f"\n[{badge}] Question : ", COULEUR_BLANC)
            q = input().strip()
            cmd = q.lower()
            if cmd in ("quit", "exit"):
                break
            elif cmd in ("reset", "clear", "effacer"):
                historique.clear()
                derniers_liens.clear()
                sources_disponibles.clear()
                ecrire("[Historique efface (0/4 echanges)]\n", COULEUR_VERT)
            elif cmd in ("sources", "liens"):
                afficher_sources()
            elif cmd in ("historique", "hist", "memoire"):
                afficher_historique()
            elif cmd in ("chat", "off", "normal"):
                mode_wiki = False
                ecrire("[Mode Wikipedia desactive -> discussion directe sans Kiwix]\n", COULEUR_VERT)
            elif cmd in ("on", "oui"):
                mode_wiki = True
                ecrire("[Mode Wikipedia active]\n", COULEUR_VERT)
            elif cmd == "wiki":
                mode_wiki = True
                webbrowser.open(KIWIX_URL)
            elif cmd.startswith("ouvrir"):
                parts = cmd.split()
                if len(parts) > 1 and parts[1] in ("tout", "tous", "all"):
                    if derniers_liens:
                        ecrire(f"[Ouverture de {len(derniers_liens)} lien(s) en cours...]\n", COULEUR_VERT)
                        for url in derniers_liens:
                            webbrowser.open_new_tab(url)
                            time.sleep(0.25)
                    else:
                        ecrire("[Aucun lien Wikipedia en memoire pour le moment]\n", COULEUR_BLANC)
                else:
                    num = int(parts[1]) - 1 if len(parts) > 1 and parts[1].isdigit() else 0
                    if 0 <= num < len(derniers_liens):
                        webbrowser.open(derniers_liens[num])
                    else:
                        ecrire("[Numero de lien invalide ou aucun lien disponible]\n", COULEUR_BLANC)
            elif q:
                poser_question_stream(q, utiliser_wiki=mode_wiki)
    finally:
        arreter_services()