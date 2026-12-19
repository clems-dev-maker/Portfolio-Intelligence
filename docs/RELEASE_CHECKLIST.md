# Checklist avant publication

- [x] Décision du titulaire : publication sans licence publique de réutilisation.
- [ ] Vérifier les droits sur le code et les ressources tierces.
- [ ] Revoir le code, les captures et tout historique Git ; ne jamais publier de données réelles.
- [ ] Exécuter CI Windows/Linux/macOS et examiner les résultats, y compris les tests ignorés.
- [ ] Vérifier les dépendances avec pip-audit ; traiter les alertes, sans les masquer.
- [ ] Tester installation vierge et interface graphique Windows.
- [ ] Vérifier les rapports fictifs et les limites financières.
- [ ] Dans l’environnement d’analyse seulement, réutiliser les deux configurations privées migrées en v3.0.54 et comparer les résultats réels localement. Ne pas les copier dans le dépôt de publication.
- [ ] Générer le ZIP, vérifier son CRC, lancer privacy-audit et release-audit.
- [ ] Relire le manifeste et effectuer une revue humaine avant tag et publication.

```bash
python create_zip.py
python -m zipfile -t Portfolio_Intelligence_v3_0_54_1_source.zip
python main.py privacy-audit --file Portfolio_Intelligence_v3_0_54_1_source.zip
python main.py release-audit --file Portfolio_Intelligence_v3_0_54_1_source.zip --manifest release_manifest_v3541.json
python main.py manifest-verify --file Portfolio_Intelligence_v3_0_54_1_source.zip --manifest release_manifest_v3541.json
```

## Dépendances

`constraints-local.txt` est un relevé des dépendances directes disponibles dans l’environnement de validation Linux, pas un lock complet ni une recommandation de sécurité. PySide6 absent de cet environnement. Pour chaque plateforme et version Python, créer un environnement vierge, installer les dépendances, tester, puis produire un relevé complet :

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt "setuptools>=84.1.0" wheel
python -m pip freeze --all > ../requirements-platform.lock
python -m pip install --no-build-isolation --no-deps -e .
python -m pip check
QT_QPA_PLATFORM=offscreen MPLBACKEND=Agg python -m pytest -q -rs -W default
python -m pip install pip-audit
python -m pip_audit -r ../requirements-platform.lock
```

Réinstaller le relevé dans un second environnement et retester. Les relevés peuvent contenir des URL privées : les relire avant partage. Un audit sans alerte ne garantit pas l’absence de vulnérabilités. Le workflow CI utilise des références d'actions
verrouillées par SHA complet, vérifiées auprès
des dépôts officiels.

## v3.0.48 — Rejeu des dépendances

La CI résout les dépendances sur chaque couple OS/Python, capture les versions installées (y compris les outils de build), puis les réinstalle dans un second venv avant les tests. Les relevés sont des artefacts CI, pas des locks à hashes ni une garantie de reproductibilité binaire. Les versions doivent être revues avant réutilisation. Aucun lock Windows/Python 3.14 n'est fourni sans exécution cible. L'archive ZIP utilise des métadonnées fixes ; l'identité binaire entre versions de zlib n'est pas garantie.

## v3.0.49 — Vérification du manifeste

```bash
python main.py manifest-verify --file Portfolio_Intelligence_v3_0_49_source.zip --manifest release_manifest_v349.json
```

Un résultat conforme vérifie la correspondance avec le manifeste, pas son authenticité ni l'absence de secrets. Conserver le manifeste de référence séparément. Relire les fichiers source, tests, documentation et captures, ainsi que l'historique Git si réutilisé. Préférer un dépôt neuf si l'historique privé ne doit pas être publié. Ne publier aucun rapport réel. Le choix de licence reste au titulaire des droits. Vérifier les licences des dépendances et des ressources redistribuées. Ne pas publier avant validation des contrôles manuels.


## v3.0.50 — Préparation du candidat

- [ ] Revoir les résultats CI Windows, Linux et macOS (Python 3.11 à 3.14).
- [ ] Vérifier les références des actions auprès de leurs dépôts officiels et les épingler par SHA avant publication.
- [ ] Revoir les fichiers suivis et l’historique dans un dépôt local neuf ; ne pas copier le dossier data.
- [ ] Choisir une licence (MIT, Apache-2.0 ou autre) après vérification des droits ; aucune licence ajoutée automatiquement.
- [ ] Vérifier les captures de démonstration et masquer les chemins locaux.
- [ ] Confirmer manuellement les limites des calculs et les tests ignorés.

```bash
python create_zip.py
python -m zipfile -t Portfolio_Intelligence_v3_0_50_source.zip
python main.py privacy-audit --file Portfolio_Intelligence_v3_0_50_source.zip
python main.py release-audit --file Portfolio_Intelligence_v3_0_50_source.zip --manifest release_manifest_v350.json
python main.py manifest-verify --file Portfolio_Intelligence_v3_0_50_source.zip --manifest release_manifest_v350.json
```

La détection de secrets est heuristique ; elle ne remplace pas la revue humaine. Les résultats CI ne sont pas présumés acquis.

## v3.0.51 — Feu vert de publication (non acquis)

- [ ] Vérifier chaque SHA du workflow auprès du dépôt officiel de l’action ; ne pas exécuter de référence non vérifiée.
- [ ] Exécuter les douze jobs CI et examiner les résultats et les tests ignorés.
- [ ] Auditer les dépendances résolues dans chaque environnement ; conserver les résultats localement et relire les relevés avant partage.
- [ ] Créer un dépôt neuf à partir du ZIP contrôlé, sans historique privé ; examiner `git ls-files` et `git diff --cached` avant tout commit.
- [ ] Choisir explicitement la licence et contrôler les droits de redistribution, notamment des dépendances.
- [ ] Relire chaque fichier et chaque capture fictive ; aucune donnée réelle ni chemin local dans les captures publiques.
- [ ] Valider manuellement les limites financières et l’interface cible.

```bash
python create_zip.py
python -m zipfile -t Portfolio_Intelligence_v3_0_51_source.zip
python main.py privacy-audit --file Portfolio_Intelligence_v3_0_51_source.zip
python main.py release-audit --file Portfolio_Intelligence_v3_0_51_source.zip --manifest release_manifest_v351.json
python main.py manifest-verify --file Portfolio_Intelligence_v3_0_51_source.zip --manifest release_manifest_v351.json
```

Ne pas réutiliser un manifeste après modification du ZIP. Le contrôle automatisé ne constitue pas une autorisation de publication.

## v3.0.54.1 — Qualification finale

Voir [FINAL_QUALIFICATION.md](FINAL_QUALIFICATION.md)
pour les résultats détaillés de la qualification.

### Contrôles locaux historiques (à répéter pour v3.0.54.1)

- [ ] Compatibilité Windows avec Python 3.14.6.
- [ ] Installation dans un environnement virtuel vierge.
- [ ] Vérification de la cohérence des dépendances.
- [x] Validation fonctionnelle de l'interface graphique Windows.
- [x] Importation et analyse des données.
- [x] Génération des rapports Excel et PDF.
- [ ] Validation du test de sécurité des liens symboliques sous Linux WSL 2.
- [x] Vérification des règles d'exclusion Git.
- [ ] Contrôle d'intégrité des sauvegardes documentaires.

- [x] Tests Windows : 351 réussis, 1 ignoré, aucun échec.
- [x] Deux scénarios de démonstration validés.
- [x] Analyse réelle et séparation des exports validées localement.
- [x] Premier commit issu de l'archive initiale auditée.

### Contrôles finaux avant publication

- [ ] Finaliser la revue documentaire.
- [ ] Effectuer la revue humaine de confidentialité.
- [x] Choix de publication sans licence publique confirmé.
- [ ] Vérifier les droits et obligations relatifs aux composants tiers.
- [ ] Régénérer l'archive source définitive.
- [ ] Vérifier l'intégrité CRC et SHA-256 de l'archive.
- [ ] Exécuter privacy-audit et release-audit.
- [ ] Générer et vérifier le manifeste de publication.
- [ ] Vérifier la concordance entre Git et l'archive.
- [ ] Contrôler le contenu de l'index et l'historique Git.
- [ ] Valider la matrice CI Windows, Linux et macOS.
- [ ] Examiner les résultats de pip-audit.
- [ ] Autoriser explicitement la publication publique.
- [ ] Publier la version officielle sur GitHub.
- [ ] Intégrer le projet au portfolio professionnel React.

### Principes de publication

- Aucune donnée financière personnelle ne doit être publiée.
- Seules les données fictives sont autorisées pour les démonstrations.
- Les sauvegardes locales et environnements virtuels sont exclus.
- Tout changement de l'archive impose de régénérer son manifeste.
- Les contrôles automatisés ne remplacent pas la revue humaine.

Aucun feu vert automatique.
