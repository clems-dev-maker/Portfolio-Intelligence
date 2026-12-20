# Portfolio Intelligence v3.0.54.1

**Application desktop d'analyse financière, de suivi de portefeuille et d'aide à la compréhension des risques.**

Développée en Python avec PySide6, Portfolio Intelligence combine traitement de données financières, visualisation interactive, analyses quantitatives, génération de rapports et mécanismes de contrôle de la confidentialité.

Ce projet de démonstration technique met en pratique des compétences en développement logiciel, ingénierie des données, finance quantitative, assurance qualité et sécurité applicative.

> Cette application ne fournit aucun conseil financier et ne constitue pas un outil de certification des données ou des valorisations.

## État du projet

- Version : 3.0.54.1
- Interface graphique : PySide6 / Qt
- Qualification Windows (v3.0.54.1, 19 décembre 2026) : 351 tests réussis, 1 ignoré, aucun échec.
- Qualification Linux de la v3.0.54.1 : voir [résultats détaillés](docs/FINAL_QUALIFICATION.md)
- Intégration continue : 12 jobs sur 12 réussis le 19 décembre 2026 (commit `7917245`), 352 tests réussis par configuration, aucun ignoré ni échec.
- Audit des dépendances de cette CI : aucune vulnérabilité connue détectée dans les 12 relevés audités.
- Publication : revue du contenu initial et des journaux CI effectuée ; contrôles de livraison de la documentation actualisée et autorisation finale encore requis.

## Fonctionnalités

### Importation et qualité des données

- Importation des transactions au format CSV.
- Importation de la valeur nette au format PDF.
- Rapprochement des données financières.
- Reconstruction des positions du portefeuille.
- Contrôles de cohérence et de qualité des données.
- Identification des écarts de valorisation.

### Analyse financière et performance

- Analyse de la composition du portefeuille.
- Suivi de la performance.
- Analyse des allocations.
- Analyse des risques.
- Look-through ETF à partir de proxies explicitement identifiés.
- Analyse des dividendes.

### Analyse quantitative

- Simulations Monte Carlo.
- Visualisation des résultats financiers.
- Analyse des expositions du portefeuille.
- Private Markets et Credit Risk : observations indépendantes, exclues de la valorisation globale.

### Interface et rapports

- Application desktop développée avec PySide6.
- Tableaux de bord et visualisations interactives.
- Génération de rapports Excel.
- Génération de rapports PDF.

### Sécurité et confidentialité

- Mode de démonstration utilisant des données fictives.
- Séparation des données personnelles et des données de démonstration.
- Contrôle des destinations d'export.
- Protection testée contre un scénario de redirection par lien symbolique.
- Audit automatisé de confidentialité des archives.
- Contrôle des fichiers autorisés à intégrer les archives sources.
- Vérification des empreintes et des tailles des fichiers au moyen d'un manifeste.

## Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Python | Logique applicative et traitement des données |
| PySide6 / Qt | Interface graphique desktop |
| pandas | Manipulation et analyse des données |
| NumPy | Calcul numérique et simulations |
| Matplotlib | Visualisation des données |
| openpyxl | Génération des rapports Excel |
| pypdf | Traitement des documents PDF |
| pdfplumber | Extraction des données PDF |
| ReportLab | Génération des rapports PDF |
| pytest | Tests automatisés |
| Git | Gestion de versions |
| GitHub Actions | Intégration continue |

## Architecture du projet

```text
Portfolio_Intelligence/
├── .github/
│   └── workflows/
│       └── ci.yml
├── docs/
│   ├── ARCHITECTURE.md
│   ├── FINAL_QUALIFICATION.md
│   ├── HISTORY.md
│   ├── RELEASE_CHECKLIST.md
│   ├── ROADMAP.md
│   └── SECURITY_AUDIT_v346.md
├── src/
│   └── portfolio_intelligence/
├── tests/
├── .gitignore
├── CHANGELOG.md
├── README.md
├── SECURITY.md
├── constraints-local.txt
├── constraints-py314.txt
├── create_zip.py
├── main.py
├── pyproject.toml
└── requirements.txt
```

Arborescence simplifiée des fichiers sources destinés à la publication.

Les données personnelles, environnements virtuels, caches, exports et archives générées ne font pas partie des sources destinées à la publication.

Pour davantage de détails, consulter la [documentation d'architecture](docs/ARCHITECTURE.md).

## Installation

Effectuer l'installation depuis un dossier neuf contenant les sources contrôlées du projet.

### Windows — Git Bash

Python 3.11 minimum. Python 3.10 n'est plus pris en charge afin de
permettre l'utilisation des versions correctives de Pillow.

La matrice CI cible Python 3.11, 3.12, 3.13 et 3.14 sous Linux,
Windows et macOS. Une qualification locale sous Windows avec
Python 3.14.6 a été réalisée le 19 décembre 2026 après le
renforcement des exigences de sécurité des dépendances.

```bash
python --version
python -m venv .venv
source .venv/Scripts/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt "setuptools>=84.1.0" wheel
python -m pip install --no-build-isolation --no-deps -e .
python -m pip check
```

### Windows — Python 3.14

Un fichier de contraintes spécifique est fourni pour la configuration Python 3.14 testée sous Windows.

Avec Python 3.14.6 disponible :

```bash
python --version
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -c constraints-py314.txt pip
python -m pip install -r requirements.txt -c constraints-py314.txt "setuptools>=84.1.0" wheel
python -m pip install --no-build-isolation --no-deps -e .
python -m pip check
```

Le fichier de contraintes fixe les versions des dépendances directes sélectionnées. Il ne constitue pas un verrou exhaustif de toutes les dépendances transitives.

### Linux — Ubuntu / WSL 2

Configuration locale testée lors de la qualification historique v3.0.52 : Ubuntu 22.04.3 LTS avec Python 3.11.9, sur un système de fichiers natif ext4. La CI Ubuntu de la v3.0.54.1 a été validée séparément ; elle ne constitue pas une nouvelle qualification locale WSL 2.

#### Prérequis système

Les bibliothèques suivantes ont été nécessaires à la qualification de PySide6 dans l'environnement Ubuntu testé :

```bash
sudo apt update
sudo apt install libgl1 libxkbcommon0 libegl1 libfreetype6 libfontconfig1
```

Des dépendances supplémentaires peuvent être nécessaires selon la distribution ou pour une utilisation graphique interactive.

#### Installation Python

Avec Python 3.11 et son module venv disponibles :

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt "setuptools>=84.1.0" wheel
python -m pip install --no-build-isolation --no-deps -e .
python -m pip check
```

## Démarrage de l'application

### Générer les données de démonstration

```bash
python main.py demo-generate
```

Les données générées sont fictives et destinées aux démonstrations et aux tests.

### Lancer l'interface graphique

```bash
python main.py gui
```

Importer les deux fichiers suivants depuis le dossier `data/demo/` :

- `demo_transactions.csv`
- `demo_valeur_nette.pdf`

Lancer ensuite l'analyse depuis l'interface.

Les rapports fictifs sont écrits dans `data/demo_exports/`.

Les deux autres CSV de démonstration sont destinés aux onglets indépendants.

Ne jamais mélanger données personnelles et données fictives.

L'interface graphique a été validée manuellement sous Windows. Les qualifications automatisées distantes utilisent le mode hors écran ; elles ne constituent pas une validation visuelle interactive de l'interface sous Linux ou macOS.

### Utilisation sans interface graphique

Après génération des données de démonstration :

```bash
python main.py analyze --transactions data/demo/demo_transactions.csv --net-worth data/demo/demo_valeur_nette.pdf
```

## Tests automatisés

### Windows

```bash
python -m pytest -q -rs -W default
```

### Linux — mode hors écran

```bash
QT_QPA_PLATFORM=offscreen MPLBACKEND=Agg python -m pytest -q -rs -W default
```

## Résultats de qualification locale

### Version actuelle v3.0.54.1 — Windows, 19 décembre 2026

| Indicateur | Qualification locale après correction des dépendances |
|---|---|
| Python | 3.14.6 |
| Installation en environnement vierge | Validée |
| Cohérence des dépendances | Validée |
| Tests réussis | 351 |
| Tests ignorés | 1 (liens symboliques indisponibles) |
| Tests en échec | 0 |
| Audit des dépendances figées | Aucune vulnérabilité connue détectée |
| Interface graphique Windows et rapports fictifs | Validés localement |

### Qualification historique v3.0.52

Campagnes de tests réalisées le 10 décembre 2026. Ces résultats historiques ne doivent pas être confondus avec ceux de la v3.0.54.1.

| Indicateur | Windows | Linux |
|---|---|---|
| Python | 3.14.6 | 3.11.9 |
| Installation en environnement vierge | Validée | Validée |
| Cohérence des dépendances | Validée | Validée |
| Tests réussis | 251 | 252 |
| Tests ignorés | 1 | 0 |
| Tests en échec | 0 | 0 |
| Temps d'exécution | 13,08 s | 9,41 s |

Résultat Linux :

```text
252 passed in 9.41s
```

### Validation du test de sécurité des liens symboliques

Le test `tests/test_demo_v344.py::test_symlink` a été ignoré sous Windows avec le motif `Symlink unavailable`.

Ce même test a été exécuté avec succès sous Linux, sans modification du code source ni désactivation des contrôles de sécurité.

```bash
QT_QPA_PLATFORM=offscreen MPLBACKEND=Agg python -m pytest tests/test_demo_v344.py::test_symlink -v -rs
```

Résultat :

```text
1 passed in 0.96s
```

Les résultats attestent de la réussite des scénarios testés dans les configurations locales indiquées. Ils ne constituent pas une certification exhaustive de sécurité.

Consulter le [rapport complet de qualification](docs/FINAL_QUALIFICATION.md) pour connaître les versions des dépendances testées, les incidents résolus et les contrôles restant nécessaires.

## Intégration continue

Le workflow GitHub Actions exécute une matrice de douze configurations.

| Système | Versions Python validées par la CI du 19 décembre 2026 | Jobs réussis |
|---|---|---|
| Ubuntu | 3.11, 3.12, 3.13, 3.14 | 4/4 |
| Windows | 3.11, 3.12, 3.13, 3.14 | 4/4 |
| macOS | 3.11, 3.12, 3.13, 3.14 | 4/4 |

Le workflow réalise notamment :

- Installation des dépendances.
- Enregistrement des versions résolues.
- Rejeu des dépendances dans un environnement isolé.
- Vérification de leur cohérence.
- Exécution des tests automatisés.
- Génération des données fictives.
- Analyse des données de démonstration.
- Génération et contrôle de l'archive source.
- Audit de confidentialité.
- Vérification du manifeste.
- Audit des vulnérabilités des dépendances avec pip-audit.

**Résultats au 19 décembre 2026 :**

| Contrôle | Première CI | Seconde CI après correction (commit `7917245`) |
|---|---|---|
| Jobs réussis | 9/12 | 12/12 |
| Tests réussis par configuration | 352 | 352 |
| Tests ignorés / en échec par configuration | 0 / 0 | 0 / 0 |
| Cohérence des dépendances | 12/12 | 12/12 |
| Audits pip-audit sans vulnérabilité connue détectée | 9/12 | 12/12 |
| Audits automatisés de confidentialité sans signal | 12/12 | 12/12 |
| Contrôles ZIP et manifestes conformes | 12/12 | 12/12 |

La première CI a échoué sur trois audits de setuptools sous Python 3.11. La seconde a réussi après les corrections de dépendances, en 4 min 43 s selon le récapitulatif GitHub Actions. Les deux journaux ont été examinés le 20 décembre 2026 ; aucun signal de divulgation n'a été identifié dans les recherches effectuées. Les avertissements d'infrastructure et de dépréciation non bloquants sont documentés dans le [rapport de qualification](docs/FINAL_QUALIFICATION.md).

Ces résultats sont ceux du code testé au commit `7917245`, et non une garantie de compatibilité avec toutes les configurations futures. Les tests sont déclenchés par les événements prévus dans le workflow (push, pull request selon les règles du dépôt, ou déclenchement manuel) ; aucune exécution permanente ou périodique n'est configurée. La documentation actualisée doit encore être contrôlée avec l'archive et le commit de livraison définitifs.

## Confidentialité des données

La publication du projet doit respecter les principes suivants :

- Aucune donnée financière personnelle dans le dépôt.
- Aucune transaction réelle ni valorisation personnelle.
- Aucun identifiant, secret ou fichier de configuration confidentiel.
- Aucun export financier personnel.
- Aucune capture d'écran contenant des données réelles.
- Aucune reprise de l'historique Git du projet privé.
- Utilisation exclusive de données fictives pour les démonstrations publiques.
- Revue humaine obligatoire avant publication.

Les mécanismes automatisés d'exclusion et d'audit complètent la revue humaine mais ne la remplacent pas.

### Confidentialité lors de l'utilisation

L'analyse classique des fichiers CSV/PDF, les calculs et les exports ne déclenchent pas de récupération de cours réseau dans les chemins examinés. L'action facultative « Récupérer cours API » interroge le service Yahoo Finance Chart (non officiel) par HTTPS : les tickers sélectionnés et, selon les besoins, les codes de devises sont inclus dans les requêtes. Le fournisseur reçoit les informations réseau habituelles (dont l'adresse IP de connexion). Les requêtes construites par ce code ne contiennent ni quantités détenues, ni montants investis, ni rapports, ni contenu des catalogues privés. Les tickers peuvent toutefois révéler indirectement les instruments suivis. Aucune garantie n'est donnée sur la conservation des requêtes par le fournisseur. Pour un usage strictement local, ne pas déclencher cette action et privilégier l'import d'un CSV de cours déjà disponible localement ; les services tiers et les extensions de l'éditeur ne sont pas couverts par l'audit du projet.

Les fichiers du dossier privé ne sont pas chiffrés par l'application. Les conserver sur un support local protégé, sans les joindre aux issues, captures publiques, journaux de diagnostic ou demandes adressées à des assistants externes.

Les commandes `privacy-audit`, `release-audit` et `manifest-verify` sont indépendantes du chargement des catalogues à partir de la v3.0.54.1 : elles fonctionnent aussi si les configurations sont absentes ou invalides. Elles ne certifient pas leur contenu ni l'absence de fuite dans des fichiers sources autorisés.


Consulter la [politique de sécurité](SECURITY.md).

## Contrôle de livraison

### Génération de l'archive source

```bash
python create_zip.py
```

### Vérification de l'intégrité ZIP

```bash
python -m zipfile -t Portfolio_Intelligence_v3_0_54_1_source.zip
```

### Audit de confidentialité

```bash
python main.py privacy-audit --file Portfolio_Intelligence_v3_0_54_1_source.zip
```

Un résultat `AUCUN_SIGNAL_DETECTE` ne dispense pas de la revue humaine.

### Génération du manifeste

```bash
python main.py release-audit --file Portfolio_Intelligence_v3_0_54_1_source.zip --manifest release_manifest_v3541.json
```

### Vérification du manifeste

```bash
python main.py manifest-verify --file Portfolio_Intelligence_v3_0_54_1_source.zip --manifest release_manifest_v3541.json
```

Le manifeste permet de comparer les empreintes et les tailles des fichiers.

Il ne constitue ni une signature numérique ni une autorisation de publication.

Toute modification des sources ou de la documentation nécessite de renouveler les contrôles de livraison.

## Documentation technique

| Document | Description |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | Architecture logicielle |
| [Qualification finale](docs/FINAL_QUALIFICATION.md) | Résultats des qualifications locales, de la CI et de la revue de publication |
| [Checklist de publication](docs/RELEASE_CHECKLIST.md) | Contrôles avant publication |
| [Sécurité](SECURITY.md) | Politique de sécurité |
| [Audit de sécurité v3.4.6](docs/SECURITY_AUDIT_v346.md) | Documentation d'audit historique |
| [Changelog](CHANGELOG.md) | Historique des modifications |
| [Historique détaillé](docs/HISTORY.md) | Évolution du projet |
| [Roadmap](docs/ROADMAP.md) | Perspectives de développement |

## Compétences techniques mises en pratique

Ce projet illustre plusieurs domaines du développement logiciel :

- Programmation Python et modularisation.
- Développement d'interfaces graphiques desktop.
- Traitement et transformation de données.
- Analyse quantitative et calcul numérique.
- Visualisation de données.
- Génération de rapports automatisés.
- Tests unitaires et tests de non-régression.
- Qualification multiplateforme.
- Gestion des dépendances et des environnements virtuels.
- Sécurité applicative et confidentialité.
- Contrôle d'intégrité des livrables.
- Mise en place et qualification d'un pipeline d'intégration continue multiplateforme.

## Limites du projet

- Les cours, proxies et modèles ne constituent pas des valorisations certifiées.
- Les simulations Monte Carlo reposent sur des hypothèses et ne prédisent pas les performances futures.
- Les contraintes locales ne constituent pas un verrou multiplateforme complet.
- Les CSV bruts doivent être importés comme texte dans les tableurs.
- Les douze configurations de la matrice CI ont été validées au 19 décembre 2026 ; les mises à jour logicielles et les environnements non testés peuvent nécessiter une nouvelle qualification.
- L'application ne constitue pas un service de conseil financier.

## Licence

© 2026 Clément Cathala. Tous droits réservés sur les éléments originaux du projet.

Aucune licence publique de réutilisation n'est accordée.

Le code source est présenté à des fins de démonstration professionnelle.

Les droits et obligations relatifs aux composants tiers doivent être respectés. La politique de copyright vise les éléments originaux du projet, et non les bibliothèques tierces, qui conservent leurs propres licences. La publication envisagée porte sur les sources du projet et non sur la redistribution des environnements Python ou de bibliothèques compilées. La revue technique des dépendances et des composants tiers est décrite dans le [rapport de qualification](docs/FINAL_QUALIFICATION.md). Elle ne constitue pas une certification juridique.

**Portfolio Intelligence v3.0.54.1**

Projet de démonstration technique associant développement logiciel, analyse de données financières, assurance qualité et confidentialité.
## Migration locale 3.0.52 → 3.0.53

Avant le premier lancement, depuis la racine du nouveau projet :

```bash
python migrate_catalog.py /chemin/vers/ancienne_archive.zip
```

Le script crée `private_data/legacy_catalog.json` sans écraser un fichier existant. Ne jamais publier ce fichier ni l’ancienne archive. Conserver les autres données locales. Redémarrer le processus après modification du catalogue. Sans catalogue, les instruments non reconnus restent non documentés ; le modèle de démonstration demeure disponible. Ce catalogue est distinct du schéma expérimental `instrument_reference.json`. La qualification historique ne vaut pas validation de cette version.

## Catalogue de tests indépendant (3.0.53.1)

Le catalogue `tests/conftest.py` est un jeu de scénarios fictif, isolé des données locales : identifiants de test avec clé de contrôle, sociétés inventées, poids arbitraires déterministes, références documentaires à un domaine réservé. Les fixtures utilisent une copie profonde par test. Il ne faut jamais y intégrer des données personnelles, même pseudonymisées. Les tests documentaires conservent leurs contrôles de format, de date, de clé, de contenu et d'intégrité.

## Migration locale 3.0.53.1 → 3.0.54

La v3.0.54 externalise les règles nominatives historiques de classification, de risque, de reconnaissance des ETF et de preuve documentaire. Les calculs financiers restent inchangés ; le mode public dispose de règles génériques et du modèle fictif de démonstration. Les rapprochements historiques ne sont pas garantis en l'absence des règles locales.

Après installation de la nouvelle version, conserver l'archive source originale v3.0.53.1 **en privé**. Depuis la racine de la v3.0.54, exécuter :

```bash
python migrate_heuristics.py "/chemin/vers/Portfolio_Intelligence_v3_0_53_1_source.zip"
```

Le script vérifie les empreintes des quatre modules sources attendus, lit leurs constantes sans exécuter l'ancien code, puis crée `private_data/legacy_heuristics.json` sans écraser un fichier existant. Il ne montre pas les valeurs extraites. Copier également le catalogue local existant `private_data/legacy_catalog.json` depuis la version précédente. Ces deux configurations sont distinctes et toutes deux nécessaires pour retrouver les rapprochements historiques. Ne jamais transmettre ni publier les fichiers privés ou l'ancienne archive.

En l'absence de configuration, les règles publiques génériques sont utilisées (les instruments non reconnus ne sont pas documentés). Un fichier heuristique invalide est refusé avec un message générique. Redémarrer l'application après modification de la configuration. Les tests utilisent des règles entièrement fictives et ne chargent pas ces fichiers privés.

La réussite des contrôles automatisés ne dispense pas de la revue humaine du code et de l'historique Git avant publication.

## Mise à jour locale 3.0.54 → 3.0.54.1

Les schémas des deux configurations privées restent inchangés. Pour un environnement d'analyse réel uniquement, copier les deux fichiers déjà migrés de la v3.0.54 (`legacy_catalog.json` et `legacy_heuristics.json`) dans `private_data/` de la version corrective. Ne pas les intégrer au dossier destiné à GitHub. Il n'est pas nécessaire de recommencer la migration depuis la v3.0.53.1 si ces fichiers locaux sont déjà valides. D'abord effectuer les tests et les analyses fictives dans une installation sans fichiers privés.
