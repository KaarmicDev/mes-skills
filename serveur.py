"""Mes Skills : le Pokédex local de tes skills, plugins et serveurs MCP de Claude Code.
Lancer : pythonw serveur.py (ou le raccourci « Mes Skills »). Bibliothèque standard uniquement."""
import base64, importlib.util, json, math, os, re, shutil, subprocess, sys, time, webbrowser
from collections import Counter
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

PORT = 47800
ICI = Path(__file__).resolve().parent
CLAUDE = Path.home() / ".claude"
SKILLS = CLAUDE / "skills"                      # LE dossier lu par Claude Code, commun aux deux comptes
CORBEILLE = CLAUDE / "skills-corbeille"         # hors de skills/ : Claude ne les charge plus, mais on peut les rendre
SAUVEGARDE = Path.home() / "Documents" / "Claude-Skill" / "skills"
TRADUCTIONS = ICI / "traductions.json"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

FICHES = ICI / "fiches.json"   # le « Pokédex » : familles, note /10, verdict, forces, faiblesses (à éditer à la main ou par Claude)

# ---------------------------------------------------------------- Développement (calculé, montré seulement dans la fiche)
_activite = {"t": 0, "c": Counter()}


def activite():
    """Vraies utilisations de chaque skill dans tes conversations : je le lis, je l'appelle, ou tu tapes /son-nom.
    (Les écritures et modifications du fichier ne comptent pas : ce n'est pas de l'usage.) Mis en cache 1 min."""
    if time.time() - _activite["t"] > 60:
        motifs = [re.compile(rb'"name":"Read","input":\{"file_path":"[^"]*?skills[\\/]+([a-z0-9-]+)[\\/]+SKILL\.md"'),
                  re.compile(rb'"name":"Skill","input":\{"skill":"([^"]+)"'),
                  re.compile(rb'<command-name>/?([a-z0-9:_-]+)</command-name>')]
        c = Counter()
        for f in (CLAUDE / "projects").rglob("*.jsonl"):
            try:
                with open(f, "rb") as fh:
                    for ligne in fh:
                        if b"SKILL.md" in ligne or b'"skill":"' in ligne or b"<command-name>" in ligne:
                            for m in motifs:
                                for x in m.findall(ligne):
                                    c[x.decode(errors="ignore").split(":")[-1]] += 1
            except OSError:
                pass
        _activite.update(t=time.time(), c=c)
    return _activite["c"]


CHIFFRES = re.compile(r"\d+(?:[.,]\d+)?\s?(?:Hz|kHz|dB|ms|BPM|bpm|%|LUFS|px|s\b|studs?)")
POIDS = {"longueur": .40, "structure": .12, "precision": .15, "exemples": .10, "outils": .10, "utilisation": .13}


def developpement(dossier, texte, usages):
    """À quel point le skill est construit (pas s'il est bon : ça, c'est la note /10 des fiches)."""
    annexes = sorted(p for p in dossier.rglob("*") if p.is_file() and p.name != "SKILL.md")
    for p in annexes:  # le skill entier = SKILL.md + ses références, que je lis aussi quand j'en ai besoin
        if p.suffix.lower() in (".md", ".txt") and p.stat().st_size < 400_000:
            texte += "\n" + p.read_text(encoding="utf-8", errors="replace")
    mots = len(re.findall(r"\w+", texte))
    f = {  # chaque facteur entre 0 et 1
        "longueur": max(0.0, min(1.0, math.log(max(mots, 150) / 150) / math.log(4000 / 150))),
        "structure": min(1.0, len(re.findall(r"^#{1,4} ", texte, re.M)) / 10),
        "precision": min(1.0, (len(CHIFFRES.findall(texte)) + len(re.findall(r"`[^`\n]{2,60}`", texte)) / 2) / 15),
        "exemples": min(1.0, texte.count("\n|") / 12 + texte.count("```") / 8),
        "outils": min(1.0, len(annexes) / 3),
        "utilisation": min(1.0, math.log2(1 + usages) / math.log2(11)),  # 10 vraies utilisations = 100 %
    }
    dev = 0.6 + 9.2 * sum(f[k] * POIDS[k] for k in POIDS)  # sur 10, jamais 0 ni 10 : il reste toujours à peaufiner
    return {"dev": round(dev, 1), "mots": mots, "usages": usages,
            "facteurs": {k: round(v * 100) for k, v in f.items()},
            "gains": {k: round(9.2 * POIDS[k] * (1 - v), 1) for k, v in f.items()},  # points de dev gagnés si ce facteur montait à 100 %
            "fichiers": [p.relative_to(dossier).as_posix() for p in annexes[:60]], "nb_fichiers": len(annexes)}


def entete(fichier):
    """Lit le bloc --- name/description --- d'un SKILL.md (valeurs sur une ou plusieurs lignes)."""
    texte = fichier.read_text(encoding="utf-8", errors="replace")
    m = re.match(r"^\ufeff?---\s*\n(.*?)\n---\s*\n?", texte, re.S)
    meta, cle = {}, None
    for ligne in (m.group(1).splitlines() if m else []):
        k = re.match(r"^([A-Za-z_-]+):\s*(.*)$", ligne)
        if k:
            cle = k.group(1)
            meta[cle] = k.group(2).strip()
        elif cle and ligne.strip():
            meta[cle] += " " + ligne.strip()
    return {k: re.sub(r"^[>|]-?\s*", "", v).strip().strip("\"'") for k, v in meta.items()}


def lire_json(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def anglais(texte):
    en = len(re.findall(r"\b(the|and|when|with|your|use|this|into|from|turns?)\b", texte, re.I))
    fr = len(re.findall(r"\b(le|la|les|des|pour|avec|une|du|et)\b", texte, re.I))
    return en > fr


def lire_skill(dossier, source, ctx, plugin=None):
    fichier = dossier / "SKILL.md"
    if not fichier.is_file():
        return None
    texte = fichier.read_text(encoding="utf-8", errors="replace")
    meta = entete(fichier)
    nom = meta.get("name") or dossier.name
    desc = meta.get("description", "")
    ident = f"{plugin}:{nom}" if plugin else nom
    fiche = ctx["fiches"].get("skills", {}).get(ident)
    famille = (fiche or {}).get("f")
    # Pas encore de fiche : rangé d'après son nom, et marqué « à évaluer » dans l'appli
    univers = ctx["fiches"].get("familles", {}).get(famille, {}).get("u") or ("roblox" if "roblox" in ident else "methode")
    tous = ctx["fiches"].get("univers", {})
    if tous and univers not in tous:  # univers qui n'existe pas chez cet utilisateur : on le range dans le premier
        univers = next(iter(tous))
    fr = ctx["trad"].get(ident) or ctx["trad"].get(nom)
    return {"id": ident, "nom": nom, "desc": fr or desc, "origine": desc if fr else "", "anglais": not fr and anglais(desc),
            "univers": univers, "famille": famille, "fiche": fiche,
            "dossier": str(dossier), "source": source, "plugin": plugin,
            **developpement(dossier, texte, ctx["usages"].get(nom, 0))}


def plugin_info(racine, cle, version, source, ctx, skills):
    info = lire_json(racine / ".claude-plugin" / "plugin.json")
    nom = info.get("name") or cle.split("@")[0]
    sks = [s for d in sorted((racine / "skills").glob("*")) if d.is_dir() and (s := lire_skill(d, "plugin", ctx, nom))]
    skills += sks
    return {"nom": nom, "version": version or info.get("version", ""), "source": source,
            "desc": ctx["trad"].get("plugin:" + nom) or info.get("description", ""), "dossier": str(racine),
            "skills": [s["nom"] for s in sks], "commandes": [p.stem for p in (racine / "commands").glob("*.md")],
            "agents": [p.stem for p in (racine / "agents").glob("*.md")]}


DESC_MCP = {
    "premiere-pro": "Pilote Adobe Premiere Pro pour le montage : timeline, effets, sous-titres, exports.",
    "Roblox_Studio": "Pilote Roblox Studio : scripts Luau, modèles 3D, scènes, tests en jeu, captures.",
}


def donnees():
    fiches = lire_json(FICHES)
    ctx = {"trad": lire_json(TRADUCTIONS), "usages": activite(), "fiches": fiches}
    skills = [s for d in sorted(SKILLS.iterdir()) if d.is_dir() and (s := lire_skill(d, "perso", ctx))] if SKILLS.is_dir() else []
    perso = len(skills)
    for d in sorted((SKILLS / "synced").glob("*/*")):  # skills du compte claude.ai, recopiés automatiquement
        if d.is_dir() and (s := lire_skill(d, "compte", ctx)):
            skills.append(s)
    plugins = []
    for cle, installs in lire_json(CLAUDE / "plugins" / "installed_plugins.json").get("plugins", {}).items():
        for inst in installs:
            plugins.append(plugin_info(Path(inst.get("installPath", "")), cle, inst.get("version", ""), "Installé en local", ctx, skills))
    for racine in sorted((CLAUDE / "plugins" / "synced").glob("*/*")):
        if racine.is_dir():
            plugins.append(plugin_info(racine, racine.name, "", "Compte claude.ai", ctx, skills))
    # Les copies synchronisées existent souvent en plusieurs exemplaires : une seule entrée par id, la première trouvée gagne
    skills = list({s["id"]: s for s in reversed(skills)}.values())[::-1]
    plugins = list({p["nom"]: p for p in reversed(plugins)}.values())[::-1]
    mcp = []
    config = lire_json(Path.home() / ".claude.json")
    sources = [("Tous les projets", config.get("mcpServers", {}))]
    for projet, v in config.get("projects", {}).items():
        sources.append((f"Projet {Path(projet).name}", v.get("mcpServers", {})))
        sources.append((f"Projet {Path(projet).name}", lire_json(Path(projet) / ".mcp.json").get("mcpServers", {})))
    for portee, serveurs in sources:
        for nom, s in serveurs.items():  # les variables d'env (souvent des clés) ne sont jamais envoyées
            cmd = s.get("url") or " ".join([Path(s.get("command", "")).name] + [str(a) for a in s.get("args", [])])
            mcp.append({"nom": nom, "portee": portee, "type": s.get("type", "http" if s.get("url") else "stdio"),
                        "commande": cmd, "desc": DESC_MCP.get(nom, "")})
    corbeille = [{"nom": d.name, "dossier": str(d), "desc": entete(d / "SKILL.md").get("description", "")}
                 for d in sorted(CORBEILLE.glob("*")) if (d / "SKILL.md").is_file()]
    nb_sauv = sum(1 for d in SAUVEGARDE.glob("*") if d.is_dir()) if SAUVEGARDE.is_dir() else 0
    manquants = sum(1 for d in SKILLS.glob("*") if d.is_dir() and d.name != "synced" and not (SAUVEGARDE / d.name).exists())
    emplacements = [
        {"titre": "Tes skills", "chemin": str(SKILLS), "nb": perso, "lu": True,
         "role": "Le seul dossier que Claude Code lit pour tes skills. Il est dans ton profil Windows, donc tes deux comptes "
                 "Claude le voient. Ajouter ou supprimer ici = ajouté ou supprimé pour les deux."},
        {"titre": "Skills du compte claude.ai", "chemin": str(SKILLS / "synced"), "nb": sum(s["source"] == "compte" for s in skills),
         "lu": True, "role": "Recopiés automatiquement depuis ton compte claude.ai (Word, PDF, navigateur…). On ne les "
                             "supprime pas ici : ils reviendraient à la prochaine synchro."},
        {"titre": "Plugins", "chemin": str(CLAUDE / "plugins"), "nb": len(plugins), "lu": True,
         "role": "Chaque plugin apporte ses propres skills, commandes et agents. Ils se gèrent avec /plugin."},
        {"titre": "Corbeille", "chemin": str(CORBEILLE), "nb": len(corbeille), "lu": False,
         "role": "Les skills que tu supprimes dans l'appli. Claude ne les lit plus, mais tu peux les restaurer."},
        {"titre": "Sauvegarde", "chemin": str(SAUVEGARDE), "nb": nb_sauv, "lu": False,
         "role": "Copie de secours de tes skills (et source pour l'onglet Chat de claude.ai). Claude Code ne la lit pas. "
                 + ("Elle contient tous tes skills actuels." if not manquants else f"Il lui manque {manquants} skill(s) récent(s).")},
    ]
    return {"prenom": fiches.get("prenom", ""), "skills": skills, "plugins": plugins, "mcp": mcp, "corbeille": corbeille, "emplacements": emplacements,
            "univers": fiches.get("univers", {}), "familles": fiches.get("familles", {}), "lacunes": fiches.get("lacunes", []),
            "plan": fiches.get("plan", []), "refontes": fiches.get("refontes", []),
            "chemin_fiches": str(FICHES)}


def signature():
    """Empreinte légère des dossiers lus par Claude : change dès qu'un skill est ajouté, modifié ou supprimé (par l'appli ou ailleurs)."""
    h = 0
    for racine in (SKILLS, CORBEILLE, CLAUDE / "plugins" / "synced", CLAUDE / "plugins" / "installed_plugins.json", FICHES):
        if racine.is_file():
            h = hash((h, racine.stat().st_mtime_ns))
            continue
        for p in racine.rglob("*") if racine.exists() else []:  # tous les fichiers (~1 000, < 0,1 s) : une référence modifiée compte aussi
            try:
                st = p.stat()
                h = hash((h, str(p), st.st_mtime_ns, st.st_size))
            except OSError:
                pass
    return str(h)


def dans(chemin, racines):
    p = Path(chemin).resolve()
    return any(p == r.resolve() or r.resolve() in p.parents for r in racines)


def ajouter(fichiers):
    """fichiers = [{chemin: 'mon-skill/SKILL.md', b64: ...}]. Un dossier racine = un skill."""
    total = sum(len(f["b64"]) for f in fichiers)
    if total > 30_000_000:
        raise ValueError("Trop lourd (30 Mo max).")
    groupes = {}
    for f in fichiers:
        parties = [p for p in f["chemin"].replace("\\", "/").split("/") if p]
        if len(parties) < 2 or any(p in ("..", ".") or ":" in p for p in parties):
            raise ValueError(f"Chemin refusé : {f['chemin']}")
        groupes.setdefault(parties[0], []).append((parties[1:], f["b64"]))
    # Un dossier « pack » qui contient plusieurs skills : on descend d'un niveau
    if len(groupes) == 1:
        (racine, contenu), = groupes.items()
        if not any(p == ["SKILL.md"] for p, _ in contenu) and any(len(p) == 2 and p[1] == "SKILL.md" for p, _ in contenu):
            groupes = {}
            for p, b in contenu:
                if len(p) >= 2:
                    groupes.setdefault(p[0], []).append((p[1:], b))
    ajoutes, ignores = [], []
    for nom, contenu in groupes.items():
        if not re.fullmatch(r"[\w.-]+", nom) or nom == "synced" or not any(p == ["SKILL.md"] for p, _ in contenu):
            ignores.append(f"{nom} (pas de SKILL.md)")
            continue
        cible = SKILLS / nom
        if cible.exists():  # jamais écraser un skill existant
            ignores.append(f"{nom} (existe déjà)")
            continue
        for parties, b64 in contenu:
            dest = cible.joinpath(*parties)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(base64.b64decode(b64))
        ajoutes.append(nom)
    return {"ajoutes": ajoutes, "ignores": ignores}


def deplacer(source, dossier_cible):
    """Déplace un dossier de skill sans jamais écraser : nom, nom-2, nom-3…"""
    cible, n = dossier_cible / source.name, 2
    while cible.exists():
        cible, n = dossier_cible / f"{source.name}-{n}", n + 1
    dossier_cible.mkdir(parents=True, exist_ok=True)
    shutil.move(str(source), str(cible))
    return cible.name


def supprimer(dossier):
    p = Path(dossier).resolve()
    if p.parent != SKILLS.resolve() or p.name == "synced" or not (p / "SKILL.md").is_file():
        raise ValueError("Seuls tes skills perso peuvent être supprimés.")
    return {"corbeille": deplacer(p, CORBEILLE)}


def restaurer(dossier):
    p = Path(dossier).resolve()
    if p.parent != CORBEILLE.resolve():
        raise ValueError("Ce dossier n'est pas dans la corbeille.")
    if (SKILLS / p.name).exists():
        raise ValueError(f"Un skill « {p.name} » existe déjà.")
    shutil.move(str(p), str(SKILLS / p.name))
    return {"restaure": p.name}


class Gestion(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def envoyer(self, code, corps, type_="application/json; charset=utf-8", cache="no-store"):
        data = corps if isinstance(corps, bytes) else json.dumps(corps, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", type_)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            return self.envoyer(200, (ICI / "index.html").read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/donnees":
            return self.envoyer(200, donnees())
        if self.path == "/api/version":
            return self.envoyer(200, {"v": signature()})
        nom = self.path[5:] if self.path.startswith("/img/") else ""
        if re.fullmatch(r"[a-z0-9-]+\.png", nom) and (ICI / "img" / nom).is_file():  # nom filtré : pas de ../
            return self.envoyer(200, (ICI / "img" / nom).read_bytes(), "image/png", "max-age=86400")
        self.envoyer(404, {"erreur": "introuvable"})

    def do_POST(self):
        # En-tête maison : un site web externe ne peut pas l'envoyer sans CORS → pas d'écriture depuis Internet
        if self.headers.get("X-Mes-Skills") != "1":
            return self.envoyer(403, {"erreur": "refusé"})
        lisibles = [SKILLS, CLAUDE / "plugins", CORBEILLE, SAUVEGARDE]
        try:
            corps = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/api/ajouter":
                return self.envoyer(200, ajouter(corps["fichiers"]))
            if self.path == "/api/supprimer":  # un skill, ou plusieurs (une catégorie, un dossier entier)
                return self.envoyer(200, {"corbeille": [supprimer(d)["corbeille"] for d in corps.get("dossiers", [corps.get("dossier")])]})
            if self.path == "/api/restaurer":
                return self.envoyer(200, restaurer(corps["dossier"]))
            if self.path == "/api/restaurer-tout":
                faits, refus = [], []
                for d in sorted(CORBEILLE.glob("*")):
                    try:
                        faits.append(restaurer(str(d))["restaure"])
                    except ValueError as e:
                        refus.append(str(e))
                return self.envoyer(200, {"restaures": faits, "refus": refus})
            if self.path == "/api/lire":
                p = Path(corps["dossier"]) / "SKILL.md"
                if not dans(p, lisibles):
                    raise ValueError("Dossier refusé.")
                return self.envoyer(200, {"texte": p.read_text(encoding="utf-8", errors="replace")})
            if self.path == "/api/ouvrir":
                if not dans(corps["dossier"], lisibles) or not Path(corps["dossier"]).exists():
                    raise ValueError("Dossier refusé.")
                os.startfile(corps["dossier"])
                return self.envoyer(200, {"ok": True})
            self.envoyer(404, {"erreur": "introuvable"})
        except Exception as e:
            self.envoyer(400, {"erreur": str(e)})


EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def fenetre():
    """Vraie fenêtre Windows (WebView2, le moteur d'Edge intégré à Windows) : pas de navigateur, pas de barre d'adresse."""
    import ctypes
    import webview
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MesSkills")  # sa propre icône dans la barre des tâches
    w = webview.create_window("Mes Skills", f"http://127.0.0.1:{PORT}/", width=1440, height=920, min_size=(900, 600), background_color="#09090b")

    def icone():
        try:
            from System import Action
            from System.Drawing import Icon
            w.native.Invoke(Action(lambda: setattr(w.native, "Icon", Icon(str(ICI / "icone.ico")))))
        except Exception:  # sans icône, la fenêtre marche quand même
            pass
    w.events.shown += icone
    # private_mode=False : le menu réduit et les petites préférences sont retenus d'une ouverture à l'autre
    webview.start(private_mode=False, storage_path=str(Path(os.environ.get("LOCALAPPDATA", ICI)) / "MesSkills-fenetre"))


def ouvrir_fenetre():
    url = f"http://127.0.0.1:{PORT}/"
    if importlib.util.find_spec("webview"):  # installé par installer.ps1
        subprocess.Popen([sys.executable, str(ICI / "serveur.py"), "--fenetre"])
    elif EDGE.exists() or CHROME.exists():  # repli : fenêtre « appli » sans barre d'adresse
        subprocess.Popen([str(EDGE if EDGE.exists() else CHROME), f"--app={url}", "--window-size=1440,920"])
    else:
        webbrowser.open(url)


if __name__ == "__main__":
    if "--fenetre" in sys.argv:
        sys.exit(fenetre())
    # Sous Windows, la réutilisation d'adresse laisse plusieurs serveurs écouter le même port : on l'interdit
    # pour que le 2e lancement échoue et se contente de rouvrir la fenêtre.
    ThreadingHTTPServer.allow_reuse_address = False
    try:
        serveur = ThreadingHTTPServer(("127.0.0.1", PORT), Gestion)
    except OSError:  # déjà lancé : on rouvre juste la fenêtre
        ouvrir_fenetre()
        sys.exit()
    if "--sans-fenetre" not in sys.argv:
        ouvrir_fenetre()
    serveur.serve_forever()
