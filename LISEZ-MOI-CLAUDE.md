# Mes Skills : consignes d'installation pour Claude

Tu es Claude Code, sur le PC de quelqu'un qui vient de recevoir ce dossier. Il veut l'appli « Mes Skills » :
une vitrine de SES skills Claude, rangés en univers et en familles, chacun noté sur 10, dans une fenêtre Windows.
L'appli (design, pages, boutons) est déjà finie. Ton travail : l'installer, puis écrire le fichier `fiches.json`
qui décrit SES skills. Tu ne modifies ni `index.html` ni `serveur.py`.

Parle-lui en français, simplement. Une seule question à lui poser : son prénom (étape 3). Pour le reste, avance seul.

## 1. Installer

Si on t'a donné un lien GitHub au lieu d'un dossier : télécharge `<lien>/archive/refs/heads/main.zip`,
dézippe-le dans un dossier neuf de `%TEMP%`, et ce dossier dézippé est `<CE DOSSIER>` ci-dessous.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "<CE DOSSIER>\installer.ps1"
```

L'installeur installe Python si besoin (winget), puis pywebview, copie l'appli dans `%LOCALAPPDATA%\Programs\MesSkills`,
crée les raccourcis (Bureau et menu Démarrer) et ouvre l'appli. Si une étape échoue, lis l'erreur et corrige-la
(Python absent du PATH, pip bloqué…) avant de continuer.

À partir de maintenant, le seul fichier que tu modifies est **`%LOCALAPPDATA%\Programs\MesSkills\fiches.json`**
(pas celui du dossier reçu). L'appli le relit toute seule toutes les 2 secondes.

## 2. Scanner ses skills

```powershell
(Invoke-WebRequest http://127.0.0.1:47800/api/donnees -UseBasicParsing).Content | Out-File "$env:TEMP\mes-skills.json" -Encoding utf8
```

Pour chaque élément de `skills` : `id` (la clé à utiliser dans les fiches, `plugin:nom` pour un skill de plugin), `desc`,
`dossier`, `source` (perso, compte, plugin), `dev` (développement /10, calculé tout seul), `usages`, `mots`.
Lis le `SKILL.md` de chaque skill (au moins l'en-tête et les grandes sections) : tu dois savoir ce qu'il fait vraiment
pour le ranger et le noter. Tu peux confier la lecture à des sous-agents s'il y en a beaucoup.

## 3. Son prénom

Demande-lui comment il s'appelle. Il s'affiche dans le message d'accueil (« Bonsoir Max · ton Pokédex de skills »).

## 4. Créer SES univers et SES familles

Ne recopie pas des catégories toutes faites : regarde ce que ses skills font et regroupe-les par grands domaines.

- **Univers** (1 à 6) : un par vrai domaine. S'il n'a que 2 grandes familles de skills, il a 2 univers. Jamais d'univers vide.
  Un univers avec 1 ou 2 skills va dans un univers voisin, sauf s'il a très peu de skills en tout.
- **Familles** (2 à 6 par univers) : des sous-groupes concrets. Une famille ne peut pas être vide.
- L'ordre dans le JSON est l'ordre dans l'appli : mets en premier ce qu'il utilise le plus.
- La clé `roblox` (et seulement elle) active la page « Couverture Roblox » du Bilan. Utilise-la seulement pour un univers de jeux Roblox.

Images chrome disponibles pour les univers (`img`) :

| img | à utiliser pour |
|---|---|
| `de` | jeux, Roblox, game design |
| `asterisque` | méthode, code, organisation de Claude |
| `livre` | documents, écriture, études |
| `globe` | web, recherche, navigateur |
| `curseur` | PC, automatisation, outils système |
| `vague` | son, musique, vidéo, montage |
| `orbite` | science, données, divers |
| `echap` | raccourcis, productivité |

Couleurs néon (`c`), une par univers : `#2ee59d`, `#c86bff`, `#ff6bd5`, `#4fd8ff`, `#fbbf24`, `#ff8a5c`.
Icônes des familles (`i`) : un nom d'icône Lucide qui existe (https://lucide.dev/icons), par exemple
`code-xml`, `palette`, `file-text`, `globe`, `wrench`, `music`, `gamepad-2`, `brain`, `shield`, `chart-line`, `camera`, `pen-line`.

## 5. Une fiche par skill

Note /10 = ce que le skill VAUT, pas sa taille. Compare-le à ce que tu sais faire sans lui et à ce qui existe ailleurs.
Sois honnête : un doublon ou un skill trop générique a une note basse.

| note | palier |
|---|---|
| 9 et plus | Exceptionnel : te fait produire un travail que tu ne saurais pas faire sans lui |
| 7,5 à 8,9 | Excellent : vrai gain de qualité |
| 6 à 7,4 | Solide : utile et fiable, quelques manques |
| 4,5 à 5,9 | Moyen : doublon, trop générique ou mal ciblé |
| 2,5 à 4,4 | Faible : à fusionner ou à refaire |
| moins de 2,5 | Inutile : à supprimer |

`v` (verdict) : `garder`, `ameliorer`, `fusionner` (mettre dans `lies` le skill qui doit le recevoir) ou `supprimer`.

## 6. Le format de fiches.json

```json
{
  "prenom": "Max",
  "univers": {
    "code": { "nom": "Code & méthode", "img": "asterisque", "c": "#c86bff", "d": "Une phrase : ce qu'on trouve dans cet univers." }
  },
  "familles": {
    "c-web": { "u": "code", "nom": "Sites web", "i": "globe", "d": "Une phrase." }
  },
  "skills": {
    "nom-du-skill": {
      "f": "c-web", "note": 7.5, "v": "garder",
      "resume": "Ce qu'il fait, en une phrase simple.",
      "quand": "Quand je m'en sers.",
      "forces": ["…", "…"], "faiblesses": ["…"],
      "action": "La prochaine amélioration la plus utile.",
      "lies": ["autre-skill"]
    }
  },
  "lacunes": [
    { "u": "code", "f": "c-web", "prio": "haute", "titre": "Skill qui manque", "pourquoi": "…", "contenu": ["…"], "idee": "…" }
  ],
  "plan": [ { "titre": "…", "detail": "…", "effort": "1 session", "gain": "…", "lies": ["nom-du-skill"] } ],
  "refontes": [ { "nom": "nouveau-skill", "titre": "…", "remplace": ["a", "b"], "pourquoi": "…", "plan": ["…"], "gain": "…" } ]
}
```

- Chaque skill renvoyé par l'API doit avoir sa fiche, sinon il apparaît « À évaluer ».
- `lacunes` (skills qui lui manquent), `plan` (les étapes d'amélioration dans l'ordre) et `refontes` (skills à reconstruire)
  remplissent la page « Bilan & conseils ». Mets-en quelques-uns s'ils sont utiles, sinon laisse les listes vides.
- Facultatif : `traductions.json` (même dossier), `{ "id-du-skill": "description en français" }` pour les skills décrits en anglais.

## 7. Vérifier

1. `python -c "import json; json.load(open(r'%LOCALAPPDATA%\Programs\MesSkills\fiches.json', encoding='utf-8'))"` : le JSON est valide.
2. Relis `/api/donnees` : chaque skill a une `fiche` non nulle, et chaque `famille` existe dans `familles`.
3. Dis-lui de regarder l'appli (elle s'est mise à jour toute seule) et résume en 3 lignes : ses univers, son nombre de skills, ses 3 meilleurs.

## Règles

- Ne supprime, ne déplace et ne modifie aucun skill pendant l'installation : tu ne touches qu'à `fiches.json` et `traductions.json`.
- Plus tard, quand il ajoute un skill, il apparaît « À évaluer » : la fiche du skill a un bouton qui copie la demande d'évaluation pour toi.
