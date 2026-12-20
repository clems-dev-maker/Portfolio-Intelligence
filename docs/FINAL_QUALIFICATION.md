# Qualification v3.0.54.1 — 18, 19 et 20 décembre 2026

Correctif de publication issu de la revue ciblée du code v3.0.54. Le nom d’archive est dérivé de la version du paquet dans le générateur et la CI. Les commandes d’audit ne chargent plus les configurations locales. Le point d’entrée `python -m portfolio_intelligence` propage les codes de retour. Les schémas privés et les calculs financiers restent inchangés.

## Qualification précédente v3.0.54 (Windows)

Le titulaire a exécuté 345 tests avec succès, un ignoré et aucun échec (27,99 s). Interface graphique, analyses de démonstration, migration des deux configurations et analyse réelle validées localement. Les rapports des deux scénarios de démonstration ont été comparés entre v3.0.53.1 et v3.0.54 : 116 feuilles, 15 055 cellules, aucun écart numérique ; 18 pages PDF comparées textuellement hors version et date. Archive locale de 150 fichiers, contrôle ZIP réussi, audit sans signal et manifeste conforme (captures du 18 décembre 2026). Les données réelles et leur analyse n'ont pas été transmises pour la comparaison.

Une revue ciblée des 150 fichiers publics a identifié un nom d'archive obsolète dans le workflow CI et le couplage des audits au chargement local ; la documentation du réseau devait également être clarifiée. Cette revue et la non-régression sur deux scénarios ne constituent pas une certification exhaustive.

## Qualification de la version corrective

| Contrôle | Résultat dans l’environnement Linux Python 3.12.16 |
|---|---|
| Référence v3.0.54 | 344 réussis, 1 ignoré |
| Tests v3.0.54.1 | 350 réussis, 1 ignoré, aucun échec |
| Couverture des lignes du paquet (référence → correctif) | 87,81 % → 87,82 % |
| Couverture des branches (référence → correctif) | 76,16 % → 76,16 % |
| Comparaison de deux scénarios via la CLI | 52 feuilles par scénario ; 7 126 et 7 268 cellules, mêmes valeurs hors version |
| Comparaison textuelle des PDF | 9 pages par scénario, identiques hors date et version |
| Audits indépendants | Tests exécutés avec configurations fictives valides, invalides ou absentes ; codes de retour bloquants vérifiés pour les deux points d’entrée |

Le test graphique est ignoré car PySide6 n'est pas installé dans cet environnement. Un avertissement de dépréciation d'un plugin pytest de l'environnement a été observé. Les contrôles de couverture portent sur le paquet dans le processus pytest ; les tests en sous-processus contrôlent également le comportement de la CLI. Les comparaisons des rapports portent sur les valeurs et le texte, pas sur leur rendu graphique.

## Qualification Windows — 19 décembre 2026

| Contrôle | Résultat |
|---|---|
| Tests automatisés réussis | 351 |
| Tests ignorés | 1 |
| Tests en échec | 0 |
| Interface graphique Windows | Validée |
| Première analyse de démonstration | Validée |
| Seconde analyse de démonstration | Validée |
| Comparaison numérique des rapports fictifs | Aucun écart numérique observé |
| Chargement des configurations privées | Validé localement |
| Analyse des données réelles | Validée localement par le titulaire |
| Séparation des exports réels et fictifs | Vérifiée |
| Archive source initiale | 151 fichiers |
| Audit automatisé de confidentialité | Aucun signal détecté |
| Manifeste initial | Conforme |
| Concordance archive et index Git initial | Vérifiée |
| Premier commit Git | Réalisé |

Les données financières personnelles et les rapports réels
restent dans l'environnement privé du titulaire.

La validation des analyses réelles a été effectuée localement
par le titulaire, sans comparaison indépendante de leurs résultats.

Le titulaire a choisi de publier le projet sans accorder
de licence publique de réutilisation.

Au moment de la qualification locale initiale, la revue du contenu, des droits et de la CI distante restait à effectuer. Les résultats ultérieurs sont consignés ci-dessous. La nouvelle archive après la mise à jour documentaire doit encore être contrôlée.

Les contrôles réalisés ne constituent pas une garantie
absolue de confidentialité ni une certification financière.

## Intégration continue et correction des dépendances — 19 décembre 2026

### Première CI et qualification locale après correction

Première exécution de la matrice GitHub Actions :

- 12 configurations exécutées.
- 9 jobs réussis.
- 3 jobs en échec lors de l'audit des dépendances
  sous Python 3.11 (setuptools).

Mesures correctives :

- setuptools >= 84.1.0.
- Pillow >= 13.0.0.
- Python 3.11 minimum.

Qualification locale après correction :

- Windows avec Python 3.14.6.
- setuptools 84.2.1 et Pillow 13.0.0.
- 351 tests réussis, 1 ignoré, aucun échec.
- pip check : aucune dépendance incompatible détectée.
- pip-audit : aucune vulnérabilité connue détectée
  dans le relevé complet des dépendances.
- Génération des données synthétiques validée.
- Export des rapports Excel et PDF validé.


### Seconde CI — commit `7917245`

Seconde exécution (CI #2) déclenchée par le push de `7917245` sur `main` ; statut Success, durée totale 4 min 43 s, selon le [récapitulatif GitHub Actions](https://github.com/clems-dev-maker/Portfolio-Intelligence/actions/runs/50519905977).

| Système | Python | Jobs réussis | Tests pytest réussis par job | Ignorés / échecs pytest par job | Audits pip-audit sans vulnérabilité connue détectée |
|---|---|---|---|---|---|
| Ubuntu | 3.11, 3.12, 3.13, 3.14 | 4/4 | 352 | 0 / 0 | 4/4 |
| Windows | 3.11, 3.12, 3.13, 3.14 | 4/4 | 352 | 0 / 0 | 4/4 |
| macOS | 3.11, 3.12, 3.13, 3.14 | 4/4 | 352 | 0 / 0 | 4/4 |
| Total | 12 configurations | 12/12 | 352 par configuration | 0 / 0 par configuration | 12/12 |

Pour chacun des douze jobs de cette seconde CI, les journaux confirment la réussite de la vérification des dépendances, la génération et l'analyse des données fictives, l'intégrité ZIP, l'audit automatisé de confidentialité (`AUCUN_SIGNAL_DETECTE (revue humaine requise)`), le contrôle de livraison (`REVUE_HUMAINE_REQUISE`) et la conformité du manifeste. Les douze audits des relevés résolus indiquent qu'aucune vulnérabilité connue n'a été trouvée.

Les tests en mode hors écran ne certifient pas le rendu interactif sous les trois systèmes. Le test de lien symbolique ignoré dans la qualification locale Windows n'a pas entraîné de test ignoré dans la CI ; les journaux pytest synthétiques ne portent pas de résultat individuel par test. La qualification WSL 2 locale documentée historiquement concerne la v3.0.52.

### Avertissements et limites

- Avertissement de dépréciation Node.js 20 pour les actions GitHub épinglées ; les jobs ont réussi. L'actualisation des actions vers des versions adaptées reste un sujet de maintenance à requalifier, sans modification du workflow dans cette mise à jour documentaire.
- Avertissements de dépréciation `punycode` dans les journaux et notices de capacité des runners macOS arm64.
- Avertissement `venv` de résolution de chemin sous Windows lors de l'audit Python 3.11 ; l'audit a abouti.
- Ces observations ne démontrent ni l'absence de vulnérabilités inconnues ni une certification exhaustive de sécurité. Le code et les dépendances résolues correspondent à cette exécution précise.

## Revue préalable à la publication — 20 décembre 2026

### Intégrité, confidentialité et historique Git

| Contrôle | Résultat et périmètre |
|---|---|
| ZIP source correspondant à `7917245` | 151 fichiers ; aucun manquant, supplémentaire, dupliqué ou différent du contenu de HEAD ; CRC réussi, manifeste conforme |
| État Git après le push de `7917245` | main et origin/main sur le même commit ; répertoire de travail sans modification signalée |
| Historique Git du dépôt neuf | Trois commits : `d484ec5`, `be02e7c`, `7917245` |
| Recherche historique ciblée des dossiers data et private_data | Aucun résultat dans l'historique examiné |
| Audit automatisé des trois instantanés Git reconstruits à partir des blobs | 151 fichiers par commit, aucun signal détecté ; revue humaine requise |
| Revue humaine ciblée | Revue initiale du contenu rapportée par le titulaire ; différences des deux derniers commits et métadonnées Git examinées |
| Journaux GitHub Actions | Deux ZIP intègres, 48 fichiers dont 24 journaux de jobs, 15 161 lignes parcourues ; revue ciblée sans signal identifié |

Le premier essai d'audit historique, à partir de `git archive`, signalait les entrées de répertoires (`PATH_FORBIDDEN`). La reconstruction des archives depuis les fichiers suivis de chaque commit a permis de contrôler les contenus sans ces entrées, sans modifier l'historique. Les métadonnées examinées utilisent l'adresse de non-réponse de GitHub pour l'auteur et le committer.

Les journaux CI des deux exécutions sont conservés à titre de preuve hors dépôt. Les 24 jobs ont exécuté les 352 tests pytest sans échec ni test ignoré ; seuls trois audits de dépendances ont échoué dans la première CI. Les commandes de démonstration utilisent les fichiers fictifs. La recherche d'indices de données financières personnelles, de secrets apparents et de chemins privés n'a pas identifié de signal ; les jetons et en-têtes d'authentification repérés sont masqués dans les journaux. Les contrôles ciblés et le masquage ne garantissent pas une confidentialité absolue. Les données réelles et exports privés restent exclus du périmètre de publication.

### Revue technique des composants tiers

Le titulaire confirme qu'à sa connaissance, aucune portion de code de projet tiers n'a été directement incorporée en dehors de l'utilisation habituelle des bibliothèques. La recherche de marqueurs de provenance dans les fichiers Python n'a signalé qu'une phrase de `tests/conftest.py` indiquant que les scénarios ne dérivent pas d'un portefeuille réel (faux positif sur « adapted from »).

L'inventaire des fichiers suivis n'a retourné aucun résultat pour les motifs recherchés de bibliothèques compilées, environnements virtuels, archives, ressources graphiques, polices ou PDF. Il s'agit de recherches ciblées, non d'une preuve exhaustive de provenance. Les licences déclarées par les distributions de l'environnement Windows Python 3.14.6 ont été examinées, dont les cas suivants :

| Composant | Licence ou conditions documentées dans la revue |
|---|---|
| PySide6 et Shiboken6 | Déclarations LGPL/GPL ; imports directs relevés dans QtCore, QtGui et QtWidgets ; aucun de ces trois modules dans la liste des modules exclusivement GPLv3 de Qt 6.12 |
| pypdfium2 | Apache-2.0 / BSD-3-Clause et licences applicables aux composants PDFium |
| cycler | BSD-3-Clause |
| kiwisolver | BSD modifiée |
| Matplotlib | Licence inspirée de la PSF |
| NumPy, pandas, Pillow, openpyxl, pypdf, pdfplumber, ReportLab | Déclarations de licence examinées dans les métadonnées locales ; elles ne couvrent pas à elles seules tous les composants internes |

Références des éditeurs et projets consultées le 20 décembre 2026 :

- [Qt 6.12 — choix de licence et modules exclusivement GPLv3](https://doc.qt.io/qt-6/licensing.html).
- [Qt — obligations GPL et LGPL](https://www.qt.io/development/open-source-lgpl-obligations).
- [pypdfium2 5.15.2 — licences](https://pypi.org/project/pypdfium2/5.15.2/).
- [Matplotlib — licence](https://matplotlib.org/stable/project/license.html).
- [cycler — licence](https://github.com/matplotlib/cycler/blob/main/LICENSE).
- [kiwisolver — déclarations de licence](https://github.com/nucleic/kiwi/blob/main/pyproject.toml).

Le périmètre retenu pour la publication est celui des sources du projet, avec installation séparée des dépendances. Les droits réservés par le titulaire concernent les éléments originaux ; ils ne changent pas les licences des composants tiers. Cette revue technique n'est ni une attestation exhaustive des droits d'auteur ni une certification juridique. Une distribution de binaires, d'environnements ou de composants tiers, ou un changement de modules, nécessiterait de réexaminer les obligations applicables.

### État de livraison de la version actuelle

Les résultats ci-dessus portent sur le commit testé `7917245` et les trois commits existants lors de la revue. Ils ne valident pas encore l'archive issue de la présente actualisation documentaire. La revue du diff final, le nouveau contrôle du contenu et de l'historique, la régénération du ZIP, son CRC et SHA-256, l'audit de confidentialité et de livraison, le manifeste et la concordance avec le commit de livraison restent à réaliser. Le prochain résultat CI doit être examiné si une nouvelle exécution est déclenchée. La publication doit rester privée jusqu'au feu vert explicite du titulaire.

Le 20 décembre 2026, le titulaire a confirmé le périmètre de publication : qualification WSL 2 historique, CI Ubuntu actuelle validée, analyses réelles validées localement sans comparaison indépendante revendiquée, publication des sources et démonstrations exclusivement synthétiques. Aucune nouvelle campagne WSL 2 ou comparaison indépendante des analyses réelles n'est exigée dans ce périmètre. La sauvegarde documentaire du commit 7917245 a été créée hors dépôt, son intégrité ZIP vérifiée et son SHA-256 calculé.

## Historique — qualifications antérieures

Les sections historiques ci-dessous conservent les résultats, limites et listes de contrôles au moment des versions concernées. Leurs tâches non cochées et leurs anciennes propositions de licence ne décrivent pas l'état actuel de la v3.0.54.1 ; se référer à la section actuelle et à [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md).

# Qualification v3.0.54 — 17 décembre 2026

Environnement de validation : Linux, Python 3.12.16 ; PySide6 non installé.

| Contrôle | Résultat |
|---|---|
| Tests v3.0.53.1 (référence dans cet environnement) | 335 réussis, 1 ignoré |
| Tests v3.0.54 | 344 réussis, 1 ignoré, 0 échec |
| Couverture des lignes du paquet (référence → nouvelle version) | 87,61 % → 87,81 % |
| Couverture des branches (référence → nouvelle version) | 75,49 % → 76,16 % |
| Migration des quatre modules sources historiques | Réussie dans un dossier isolé |
| Comparaison de deux scénarios de démonstration | 52 feuilles Excel par scénario, 7 126 et 7 268 cellules comparées ; mêmes contenus hors numéro de version, avec et sans règles migrées |
| Sondes synthétiques de compatibilité historique | 77 noms de test, 23 sondes d'identité ETF, 16 sondes de domaines documentaires ; résultats comparés identiques, y compris les calculs de risque sur le portefeuille fictif |

Les nombres de cellules comprennent les cellules vides ; la comparaison porte sur les valeurs des feuilles et non sur leurs styles ou les PDF. Les six analyses ont produit les rapports Excel et PDF. L'ancien code a été exécuté uniquement dans la campagne comparative isolée, pas dans le script de migration. La migration ne requiert aucune transaction réelle. La validation ne couvre pas les données personnelles du titulaire, qui restent locales.

La v3.0.53.1 a été validée localement par le titulaire sous Windows : 336 tests réussis, 1 ignoré, interface, deux démonstrations et une analyse réelle avec sorties séparées ; archive de 147 fichiers, manifeste conforme. La v3.0.54 a ensuite été validée sous Windows par le titulaire le 18 décembre 2026 (voir bilan ci-dessus). La revue humaine, la CI multiplateforme et la vérification des droits/licence restent requises avant publication.

## Historique des qualifications antérieures

# Qualification v3.0.53.1 — Linux : tests automatisés validés ; publication en attente

Campagne locale de comparaison du code v3.0.53 et v3.0.53.1 : Python 3.12.16 sous Linux. Référence : 331 tests réussis, 1 ignoré. Nouvelle version : 335 tests réussis, 1 ignoré, aucun échec. La couverture des lignes du paquet reste identique (3316 / 3785, soit 87,61 %). La couverture des branches reste également identique (1001 / 1326, soit 75,49 %) ; aucune ligne ou branche couverte dans la version de référence n’est perdue. Le module GUI interactif est ignoré en l'absence de PySide6 dans cet environnement. Les moteurs financiers sont inchangés ; seuls les libellés de version, les tests et la documentation évoluent.

La confidentialité est vérifiée de manière ciblée ; les règles historiques de classification et de risque contiennent encore des noms d'entreprises (heuristiques de production conservées à l'identique), qui nécessitent une revue humaine avant publication. Aucun contrôle automatisé ne constitue une garantie absolue de confidentialité. Ne pas publier cette archive avant cette revue, l'audit de l'historique Git, la qualification Windows et la CI distante.

Les résultats suivants sont historiques (v3.0.52) et ne certifient pas la v3.0.53.1.

# Qualification finale — v3.0.52

Date de qualification locale : 10 décembre 2026.

Statut : campagnes de tests locales Windows et Linux validées. Revue humaine finale requise avant publication. Aucun résultat CI distant présumé acquis.

## 1. Synthèse de qualification

| Indicateur | Windows | Linux |
|---|---|---|
| Python | 3.14.6 | 3.11.9 |
| Installation en environnement vierge | Validée | Validée |
| Installation en mode éditable | Validée | Validée |
| pip check | Conforme | Conforme |
| Tests réussis | 251 | 252 |
| Tests ignorés | 1 | 0 |
| Tests en échec | 0 | 0 |
| Temps d'exécution | 13,08 s | 9,41 s |
| Test de sécurité test_symlink | Ignoré | Réussi |

Les résultats concernent les configurations locales effectivement testées. Ils ne constituent pas une certification exhaustive de sécurité ou de compatibilité multiplateforme.

## 2. Qualification Windows

Environnement Python 3.14.6, 64 bits.

Contrôles réalisés :

- Installation dans un environnement virtuel vierge.
- Validation des contraintes Python 3.14.
- Installation du projet en mode éditable.
- Vérification de la cohérence des dépendances.
- Validation manuelle de l'interface graphique.
- Validation des imports, de l'analyse et des exports.
- Exécution de la suite complète des tests.

Résultat : 251 tests réussis, 1 test ignoré, aucun échec.

Le test `tests/test_demo_v344.py::test_symlink` a été ignoré avec le motif `Symlink unavailable`.

La création du lien symbolique a déclenché une exception OSError. La cause système précise n'a pas été déterminée.

Ce scénario a ensuite été validé sous Linux sans modification du test.

## 3. Qualification Linux

Environnement :

- Ubuntu 22.04.3 LTS.
- WSL 2.
- Python 3.11.9.
- pip 24.0.
- pytest 9.2.0.
- Système de fichiers natif ext4.
- Environnement virtuel Python isolé.
- Exécution des tests en mode graphique hors écran.

La qualification a été réalisée à partir d'une archive source contrôlée, extraite dans un répertoire distinct du projet privé.

Contrôles réalisés :

- Vérification de l'identité SHA-256 de l'archive transférée.
- Vérification de l'intégrité ZIP.
- Extraction de 140 fichiers sources.
- Création d'un environnement virtuel vierge.
- Installation des dépendances Python.
- Enregistrement des versions résolues dans un fichier de verrouillage local.
- Installation du projet en mode éditable.
- Vérification pip check.
- Résolution des dépendances natives de Qt.
- Exécution du test de sécurité relatif aux liens symboliques.
- Exécution de la suite complète des tests.

Commande de qualification :

```bash
QT_QPA_PLATFORM=offscreen MPLBACKEND=Agg python -m pytest -q -rs -W default
```

Résultat observé :

```text
252 passed in 9.41s
```

Aucun test ignoré, aucun échec et aucun avertissement affiché.

## 4. Validation du mécanisme de sécurité des liens symboliques

Test concerné :

`tests/test_demo_v344.py::test_symlink`

Le test vérifie le rejet d'une destination d'export de démonstration redirigée par un lien symbolique vers un répertoire non autorisé.

Commande :

```bash
QT_QPA_PLATFORM=offscreen MPLBACKEND=Agg python -m pytest tests/test_demo_v344.py::test_symlink -v -rs
```

Résultat sous Linux :

```text
1 passed in 0.96s
```

Le scénario de sécurité a été validé sans modification du code source, du test ou des permissions de création des liens symboliques.

Cette validation concerne le scénario testé et ne constitue pas une garantie exhaustive contre toutes les formes de contournement des chemins d'accès.

## 5. Dépendances natives Linux

La collecte initiale des tests sous Linux a été interrompue par des bibliothèques système nécessaires à PySide6.

Bibliothèques identifiées :

| Bibliothèque | Paquet Ubuntu |
|---|---|
| libGL.so.1 | libgl1 |
| libxkbcommon.so.0 | libxkbcommon0 |
| libEGL.so.1 | libegl1 |
| libfreetype.so.6 | libfreetype6 |
| libfontconfig.so.1 | libfontconfig1 |

Installation des prérequis identifiés :

```bash
sudo apt update
sudo apt install libgl1 libxkbcommon0 libegl1 libfreetype6 libfontconfig1
```

Après installation :

- Aucune bibliothèque manquante signalée par ldd pour QtWidgets.abi3.so.
- Importation de PySide6.QtWidgets réussie.
- Suite complète des 252 tests réussie.

Aucune modification du code source ni rétrogradation des dépendances Python n'a été nécessaire.

Ces prérequis ont été validés pour la campagne de tests sous Ubuntu 22.04 LTS. Des dépendances supplémentaires peuvent être nécessaires pour une utilisation graphique interactive ou sur d'autres distributions.

## 6. Versions des dépendances testées

| Dépendance | Windows | Linux |
|---|---|---|
| pandas | 2.3.3 | 3.1.2 |
| numpy | 2.3.5 | 2.4.6 |
| openpyxl | 3.1.5 | 3.1.5 |
| pypdf | 5.9.0 | 7.3.1 |
| pdfplumber | 0.11.9 | 0.11.11 |
| matplotlib | 3.10.8 | 3.11.2 |
| PySide6 | 6.12.1 | 6.12.1 |
| reportlab | 4.4.9 | 5.1.3 |
| pytest | 9.0.2 | 9.2.0 |

Aucune régression détectée par les suites de tests exécutées dans ces deux configurations.

Le fichier de verrouillage Linux a été généré localement. Son rejeu dans un second environnement vierge reste à valider.

La réussite des tests et de pip check ne dispense pas d'un audit des vulnérabilités des dépendances.

## 7. Intégrité et confidentialité de l'archive source

Contrôles effectués avant la présente mise à jour documentaire :

- 140 fichiers candidats Git.
- 140 fichiers dans l'archive ZIP.
- Listes de fichiers identiques.
- Aucun écart de contenu entre les fichiers candidats et les fichiers archivés.
- Présence de constraints-py314.txt.
- Intégrité ZIP validée.
- Audit automatisé de confidentialité : AUCUN_SIGNAL_DETECTE (revue humaine requise).

Ces résultats concernent l'archive contrôlée avant modification de la documentation.

Toute modification ultérieure impose une régénération de l'archive, un nouvel audit et une nouvelle comparaison des contenus.

La revue humaine de confidentialité reste obligatoire.

## 8. Dépôt neuf

Extraire uniquement le ZIP contrôlé dans un dossier vide, distinct du projet privé.

Ne pas copier les données, exports, captures personnelles ou historique Git.

Après revue de chaque fichier, initialiser Git localement si le dépôt n'existe pas déjà :

```bash
git init -b main
```

Après validation de la confidentialité et de la licence, indexer explicitement les fichiers autorisés :

```bash
git add -- .github .gitignore README.md CHANGELOG.md SECURITY.md constraints-local.txt constraints-py314.txt create_zip.py main.py pyproject.toml requirements.txt docs src tests
git diff --cached --stat
git diff --cached
python -m pytest -q -rs -W default
```

Si un fichier LICENSE est ajouté après validation des droits, le contrôler et l'indexer explicitement.

Vérifier la liste et le contenu des fichiers indexés, ainsi que leur correspondance avec l'archive source finale.

Ne pas pousser avant revue des fichiers indexés et de la licence.

Créer d'abord un dépôt distant privé, sans importer d'ancien historique.

Vérifier également les métadonnées d'auteur Git avant publication.

## 9. CI et dépendances

Vérifier les deux SHA utilisés dans le workflow auprès des dépôts officiels actions/checkout et actions/setup-python avant exécution.

Matrice CI prévue :

- Ubuntu, Windows et macOS.
- Python 3.11, 3.12, 3.13 et 3.14.
- Douze configurations.

Examiner les douze jobs et les tests ignorés.

Vérifier notamment l'exécution effective du test test_symlink sur les environnements compatibles.

Prévoir l'installation conditionnelle des dépendances natives nécessaires sous Linux.

Les relevés de dépendances ne sont plus téléversés comme artefacts ; conserver les relevés locaux après revue.

Examiner les alertes pip-audit sans les masquer.

Tester l'interface Windows manuellement.

Les résultats de la CI de la v3.0.54.1 sont présentés dans la section actuelle en tête du document.

## 10. Licence

Décision réservée au titulaire des droits : MIT, Apache-2.0 ou autre licence adaptée.

Vérifier les droits sur le code et les ressources tierces et les obligations des dépendances.

Aucun fichier LICENSE ajouté automatiquement.

## 11. Présentation aux recruteurs

Présenter une application Python/PySide6 avec imports, rapprochement, analytics, risque, Monte Carlo et rapports.

Valoriser :

- L'architecture logicielle.
- Les tests automatisés.
- La qualification locale Windows et Linux.
- La gestion des dépendances.
- Les mécanismes de confidentialité.
- Les contrôles d'intégrité des archives.
- La préparation de l'intégration continue.

Montrer exclusivement des données fictives et masquer les chemins locaux.

Expliquer les limites des proxies et l'absence de certification financière.

Ne revendiquer que les tests réellement exécutés.

## 12. Feu vert manuel

### Validations locales acquises

- [x] Installation en environnement vierge sous Windows.
- [x] Installation en environnement vierge sous Linux.
- [x] Vérification pip check sous Windows et Linux.
- [x] Campagne Windows : 251 tests réussis, 1 ignoré.
- [x] Campagne Linux : 252 tests réussis, aucun ignoré.
- [x] Validation du test de sécurité test_symlink sous Linux.
- [x] Identification des prérequis système Linux.
- [x] Interface Windows et rapports fictifs validés.

### Contrôles restant obligatoires avant publication

- [ ] Rejeu du fichier de verrouillage Linux.
- [ ] Mise à jour du README et du workflow CI.
- [ ] Revue humaine du code, des fichiers Git et des captures.
- [ ] Licence et droits validés.
- [ ] SHA des actions vérifiés.
- [ ] Douze jobs CI examinés et dépendances auditées.
- [ ] ZIP final régénéré et contrôlé.
- [ ] Audit final de confidentialité.
- [ ] Manifeste final conforme.
- [ ] Correspondance entre l'archive finale et l'index Git.
- [ ] Historique Git et métadonnées d'auteur vérifiés.
- [ ] Autorisation explicite de publication.

Aucune publication publique ne doit intervenir avant validation de l'ensemble des contrôles obligatoires.