# Roadmap Portfolio Intelligence

## Versions validées

- v2.0 Foundation
- v2.1 Dashboard Desktop
- v2.2 Analytics Dashboard
- v2.3 Risk Dashboard
- v2.4 Performance Dashboard
- v2.5 Look-Through Dashboard
- v2.6 Reports Dashboard

## Perspectives historiques de développement
Cette section conserve les perspectives de développement
formulées lors des premières versions du projet.
Elle constitue une trace historique et ne représente
pas la feuille de route actuelle.

- v2.7 Monte Carlo Dashboard
- v2.8 Allocation Optimizer
- v2.9 Alerts Dashboard
- v3.0 Professional Edition avec base locale, historique et packaging Windows

## Historique des évolutions v3.x
Les descriptions suivantes retracent les évolutions
successives du logiciel. Les perspectives et limites
mentionnées correspondent au contexte de chaque version.

### v3.0.11
Pont de valorisation par position, exports CSV et Excel, diagnostic mensuel conservateur.

### v3.0.12
Tolérance bornée sur les clôtures et les taux FX, dates sources dans le journal, contrôle des rejets, tests de non-régression. Les cours non mappés et les erreurs HTTP ne sont pas corrigés par hypothèse.

### v3.0.20
Module Private Markets indépendant : observations NAV/courtier, historique CSV, conversion explicite et contrôles. XIRR et intégration aux rapports globaux différés. v3.0.21 : risque de crédit envisagé.

### v3.0.21
Credit Risk : observations indépendantes et export CSV. À compléter : agrégation émetteurs, rapports globaux, calcul actuariel et validation graphique Windows.

### v3.0.22
Contrôles crédit avancés et alertes CSV/GUI, scénarios indicatifs, compatibilité ancien CSV. Graphiques dédiés et historique de notations à poursuivre.

### v3.0.22.1 — Financial & Reporting Integrity

Voir README. À vérifier sur données réelles : valorisation par instrument, liquidités inconnues, opérations sur titres, rapprochement des rapports et interface Windows.


### v3.0.23 — Holdings Reconciliation
Audit par identifiant des positions ouvertes et du proxy achats moins ventes. Export `rapprochement_holdings_v323.csv`, feuilles Holdings Scope et Holdings Scope Summary, synthèse GUI et PDF. Les trois moteurs partagent déjà le même proxy ; aucun poids fictif ajouté aux positions exclues. Le rebasage existant reste une hypothèse non certifiée.

### v3.0.24 — Exposure Integrity Engine
Inventaire exhaustif, suppression du rebasing, couverture en nombre, flux privés séparés, risque monétaire indisponible sans valorisation. Étape suivante : connecter les valorisations individuelles vérifiées au moteur et contrôler leur date et devise.

### v3.0.27

Classification locale des instruments audités, couverture des modèles actions sur proxy positif, chevauchements multi-instruments, clarification des périmètres et correction des pourcentages PDF. Prochain chantier : sources émetteurs datées et valorisations individuelles vérifiables.

### v3.0.28
- Couverture par mandat local, distinction hors périmètre et inconnus ; aucun poids ajouté.
- Étape suivante : sources officielles datées et vérification indépendante des identités et compositions.

- v3.0.29 : revue documentaire ETF, mandats factoriels locaux, contrôles structurels des compositions. Valorisation et certification indépendante restent à venir.

### v3.0.31
- Import documentaire local via CLI, contrôles ISIN/dates/poids, SHA-256, revue manuelle obligatoire.
- À venir : import GUI, conservation des originaux et renouvellement versionné des preuves.

- v3.0.32 : contrôle de concordance du contenu archivé, sans certification indépendante.

- v3.0.33 : contrôle textuel du PDF de registre et renforcement de la revue locale, sans certification indépendante.

### v3.0.36
- Catalogue de références officielles Smart Beta et distinction physique/synthétique.
- À poursuivre : archivage des documents, revue locale et compositions complètes datées.

- v3.0.39 : validation locale des preuves ETF.

### v3.0.42 — Public Release Readiness Engine
- Démonstration fictive reproductible, audit de publication et manifeste SHA-256.
- Revue humaine et certification documentaire ETF toujours nécessaires.

### v3.0.43
Synthetic multi-asset scenario, explicit demo report labels, separated automatic exports, synthetic ETF model and independent private/credit fixtures. Remaining: Windows GUI validation, manual workflow isolation, real-data regression and human publication review.

### v3.0.44 — Demo Isolation & Export Safety
- Contrôles de mode, invalidation des résultats lors du changement de sources, destinations d'export fictif dédiées.
- Statuts PDF fictifs, périmètre ETF documentaire et mandat Quality fictif explicites.
- Tests de non-régression ; validation GUI Windows et revue humaine de publication restantes.

### v3.0.45 — Demo Integrity & GitHub Readiness

- Registre fictif sans priorité documentaire ; progression non applicable et file Smart Beta vide.
- Refus des audits mixtes ; tests de non-régression des instruments réels.
- Publication conditionnée à la revue humaine et aux tests sur Windows.

### v3.0.46 — Final Security & Code Audit
Durcissement ciblé des archives et exports XLSX ; revue manuelle et validation Windows encore requises avant publication.

## État actuel — v3.0.54.1

### Final Release Qualification

La version v3.0.54.1 constitue la version candidate
à la première publication publique du projet.

Les travaux de qualification portent sur :

- La validation fonctionnelle sous Windows.
- La compatibilité avec Python 3.11 à 3.14 dans la matrice CI et avec Python 3.14.6 sous Windows en local.
- La qualification Linux historique (WSL 2) et la qualification distante Ubuntu, à distinguer.
- La reproductibilité de l'installation.
- Les tests automatisés de non-régression.
- La sécurité et la confidentialité des données.
- L'intégrité des archives de distribution.
- La mise en place et la qualification de l'intégration continue multiplateforme.
- La cohérence de la documentation technique.

Les résultats et les limites de la qualification
sont documentés dans [FINAL_QUALIFICATION.md](FINAL_QUALIFICATION.md).

## Prochaines étapes — état au 20 décembre 2026

- [x] Créer le premier commit local à partir de l'archive initiale auditée.
- [x] Confirmer le choix de publication sans licence publique de réutilisation sur les éléments originaux.
- [x] Valider l'intégration continue sur GitHub au commit `7917245` : 12/12 jobs réussis et 352 tests réussis par configuration.
- [x] Examiner les audits de dépendances de la CI et corriger les alertes initiales.
- [x] Effectuer la revue ciblée de confidentialité des trois commits existants et des journaux des deux CI.
- [x] Réaliser la revue technique des composants tiers dans le périmètre des sources, sans certification juridique.
- [x] Approuver le périmètre de qualification locale et contrôler la sauvegarde documentaire.
- [ ] Finaliser et relire la documentation.
- [ ] Régénérer et auditer l'archive source définitive ; vérifier son CRC, SHA-256, manifeste et sa concordance avec Git.
- [ ] Examiner le diff et l'historique finaux, les captures destinées au public et toute nouvelle exécution CI.
- [ ] Obtenir l'autorisation explicite de passage en public.
- [ ] Publier officiellement la version v3.0.54.1.
- [ ] Intégrer le projet au portfolio professionnel React.

### Maintenance envisagée après publication

- Actualiser les actions GitHub signalées comme ciblant Node.js 20, avec références SHA vérifiées et requalification.
- Envisager un audit périodique des dépendances si le titulaire le souhaite. Aucun déclenchement périodique n'est ajouté dans la présente version.
