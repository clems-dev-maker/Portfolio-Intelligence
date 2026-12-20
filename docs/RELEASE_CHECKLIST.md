# Checklist avant publication

État de la v3.0.54.1 au 20 décembre 2026 (qualification CI du commit `7917245`, avant validation de la présente actualisation documentaire).

- [x] Décision du titulaire : publication sans licence publique de réutilisation sur les éléments originaux.
- [x] Revue technique des droits et des ressources tierces dans le périmètre sources uniquement ; inventaire, vérifications ciblées et déclaration du titulaire, sans certification juridique.
- [x] Audit automatisé des trois commits existants, revue ciblée des différences et métadonnées Git, examen des journaux CI ; aucun signal de divulgation identifié dans le périmètre contrôlé.
- [x] Exécuter CI Windows/Linux/macOS et examiner les résultats : 12/12 jobs réussis après correction, 352 tests réussis par job, aucun ignoré ni échec.
- [x] Vérifier les dépendances avec pip-audit : alertes initiales traitées ; aucun signal de vulnérabilité connue dans les 12 relevés de la seconde CI.
- [x] Tester installation vierge et interface graphique Windows.
- [x] Vérifier les rapports fictifs et documenter les limites financières.
- [x] Dans l'environnement d'analyse uniquement, valider la réutilisation des configurations privées et l'analyse réelle avec séparation des exports, selon le titulaire.
- [x] Périmètre approuvé : analyses réelles validées localement, sans comparaison indépendante revendiquée. Publication limitée aux démonstrations synthétiques.
- [ ] Relire le diff documentaire, le contenu final et toute capture destinée à la publication ; ne jamais publier de données réelles.
- [ ] Générer le ZIP final, vérifier son CRC et SHA-256, lancer privacy-audit et release-audit.
- [ ] Relire et vérifier le manifeste, comparer au commit de livraison et effectuer une revue humaine avant tag et publication.

Les résultats acquis portent sur les versions et environnements identifiés dans [FINAL_QUALIFICATION.md](FINAL_QUALIFICATION.md). Les contrôles finaux ci-dessous ne sont pas présumés réussis.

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

## Contrôles historiques (v3.0.48 à v3.0.51)

Les sections suivantes conservent les tâches et procédures propres aux anciennes versions. Pour la publication actuelle, utiliser la checklist v3.0.54.1.

### v3.0.48 — Rejeu des dépendances

La CI résout les dépendances sur chaque couple OS/Python, capture les versions installées (y compris les outils de build), puis les réinstalle dans un second venv avant les tests. Les relevés sont des artefacts CI, pas des locks à hashes ni une garantie de reproductibilité binaire. Les versions doivent être revues avant réutilisation. Aucun lock Windows/Python 3.14 n'est fourni sans exécution cible. L'archive ZIP utilise des métadonnées fixes ; l'identité binaire entre versions de zlib n'est pas garantie.

### v3.0.49 — Vérification du manifeste

```bash
python main.py manifest-verify --file Portfolio_Intelligence_v3_0_49_source.zip --manifest release_manifest_v349.json
```

Un résultat conforme vérifie la correspondance avec le manifeste, pas son authenticité ni l'absence de secrets. Conserver le manifeste de référence séparément. Relire les fichiers source, tests, documentation et captures, ainsi que l'historique Git si réutilisé. Préférer un dépôt neuf si l'historique privé ne doit pas être publié. Ne publier aucun rapport réel. Le choix de licence reste au titulaire des droits. Vérifier les licences des dépendances et des ressources redistribuées. Ne pas publier avant validation des contrôles manuels.


### v3.0.50 — Préparation du candidat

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

### v3.0.51 — Feu vert de publication (non acquis à cette version)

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

### Contrôles locaux de la v3.0.54.1

- [x] Compatibilité Windows avec Python 3.14.6.
- [x] Installation dans un environnement virtuel vierge.
- [x] Vérification de la cohérence des dépendances.
- [x] Validation fonctionnelle de l'interface graphique Windows.
- [x] Importation et analyse des données.
- [x] Génération des rapports Excel et PDF.
- [x] Périmètre approuvé : qualification WSL 2 historique v3.0.52 ; CI Ubuntu v3.0.54.1 validée. Aucune nouvelle qualification locale WSL 2 revendiquée.
- [x] Vérification des règles d'exclusion Git.
- [x] Sauvegarde documentaire du commit 7917245 : CRC ZIP vérifié et SHA-256 calculé.

- [x] Tests Windows : 351 réussis, 1 ignoré, aucun échec.
- [x] Deux scénarios de démonstration validés.
- [x] Analyse réelle et séparation des exports validées localement.
- [x] Premier commit issu de l'archive initiale auditée.

### Contrôles finaux avant publication

- [ ] Finaliser la revue documentaire et faire approuver le diff.
- [x] Effectuer la revue ciblée de confidentialité du dépôt au commit `7917245` et des trois commits existants ; examiner les journaux des deux CI.
- [x] Choix de publication sans licence publique de réutilisation des éléments originaux confirmé.
- [x] Revue technique des composants tiers effectuée dans le périmètre de publication source ; limites consignées dans le rapport de qualification.
- [ ] Régénérer l'archive source définitive.
- [ ] Vérifier l'intégrité CRC et SHA-256 de l'archive.
- [ ] Exécuter privacy-audit et release-audit.
- [ ] Générer et vérifier le manifeste de publication.
- [ ] Vérifier la concordance entre Git et l'archive définitive.
- [ ] Contrôler le contenu final indexé, le nouvel historique et toute capture publique.
- [x] Valider la matrice CI Windows, Linux et macOS au commit `7917245` (12 jobs sur 12).
- [x] Examiner les résultats de pip-audit des deux exécutions précédentes ; 12/12 relevés sans vulnérabilité connue détectée après correction.
- [ ] Examiner la CI du commit de livraison si déclenchée après la mise à jour documentaire, et vérifier ses journaux avant passage en public.
- [x] Périmètre des contrôles locaux approuvé par le titulaire le 20 décembre 2026.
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
