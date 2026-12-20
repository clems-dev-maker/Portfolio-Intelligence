# Changelog

## 3.0.54.1 — Correction de qualification et de publication

- Nom de l’archive dérivé de la version du paquet, commun au générateur et à la CI.
- Imports financiers différés : contrôles de confidentialité, de livraison et de manifeste indépendants des configurations locales.
- Code de retour propagé par le point d’entrée Python -m.
- Documentation des appels réseau facultatifs et de la qualification de la v3.0.54 ; tests ciblés de non-régression.
- Aucun changement des formules financières ou des schémas privés.

- Renforcement de la sécurité des dépendances avant publication :
  setuptools >= 84.1.0 et Pillow >= 13.0.0.
- Version minimale de Python relevée à 3.11.
- Première exécution CI : 9 jobs réussis et 3 échecs liés
  à l'audit de setuptools sous Python 3.11.
- Qualification locale du 19 décembre 2026 sous Windows
  et Python 3.14.6 : 351 tests réussis, 1 test ignoré
  (liens symboliques indisponibles), aucun échec.
- Audit local pip-audit : aucune vulnérabilité connue
  détectée dans les dépendances figées.
- Génération des données synthétiques et des rapports
  Excel et PDF validée.
- Seconde exécution CI du 19 décembre 2026 (commit `7917245`) :
  12 jobs réussis sur 12, 352 tests réussis par configuration,
  aucun test ignoré ni en échec (Ubuntu, Windows et macOS,
  Python 3.11 à 3.14).
- Audits des dépendances résolues dans cette seconde CI :
  aucune vulnérabilité connue détectée dans les 12 relevés.
- Concordance vérifiée entre l'archive source de 151 fichiers
  et le contenu du commit `7917245`.
- Revue du 20 décembre 2026 : audit automatisé des trois commits
  de l'historique du dépôt neuf sans signal détecté ; examen
  des différences des deux derniers commits, des métadonnées
  Git et des journaux des deux exécutions CI.
- Revue technique des composants tiers : inventaire des licences,
  recherche ciblée de bibliothèques embarquées et de provenance ;
  aucun signal non résolu dans ce périmètre, sans certification juridique.
- Actualisation documentaire avant première publication publique ;
  nouvelle qualification des livrables et autorisation manuelle
  encore requises. Aucun changement fonctionnel ni du workflow.

## 3.0.54 — Externalisation des heuristiques historiques

- Règles nominatives et domaines documentaires externalisés vers une configuration locale exclue des archives.
- Migration locale vérifiant les modules de la v3.0.53.1, sans exécuter le code historique ni afficher les règles.
- Règles génériques publiques, modèle fictif indépendant et tests de migration, de confidentialité et de non-régression.
- Qualification Windows et revue humaine avant publication toujours requises.

## 3.0.53.1 — Catalogue de tests indépendant

- Catalogue de tests entièrement synthétique : identifiants fictifs, sociétés inventées, pondérations de scénarios et émetteurs de test.
- Adaptation des assertions documentaires et financières sans modification des moteurs de production.
- Remplacement des identifiants et exemples de marché spécifiques dans les tests concernés. Aucune publication automatique.

## 3.0.53 — Privacy Isolation & Final Release Hardening

- Catalogues locaux externalisés ; migration depuis une archive 3.0.52.
- Identifiants de test synthétiques et références documentaires de test génériques.
- Qualification finale et revue humaine encore requises.

## 3.0.52 — Final Release Qualification

- Guide de qualification, dépôt neuf et revue de licence.
- Contrôle local des fichiers suivis avant publication.
- CI : vérification du manifeste conservée ; publication des relevés de dépendances supprimée par prudence.
- Aucun changement des moteurs financiers.

## 3.0.51 — Release Hardening & Publication Readiness

- Exclusions de répertoires sensibles imbriqués et détection de jetons supplémentaires.
- Création ZIP avec fichier temporaire unique et nettoyage en cas d’échec.
- CI : références SHA à vérifier auprès des dépôts officiels, contrôles CRC et confidentialité explicites.
- Checklist de publication actualisée ; licence laissée au titulaire des droits.
- Aucun changement des moteurs financiers.

## 3.0.50 — Release Candidate Preparation

- CI étendue à macOS, délai maximal, identifiants checkout non persistés.
- Détection supplémentaire de secrets et exclusions Git.
- Checklist de revue humaine et préparation de licence.
- Aucun changement des moteurs financiers.

## 3.0.49 — Release Readiness

- Vérification indépendante du manifeste via `manifest-verify`, intégrée à la CI.
- Documentation de revue humaine et choix de licence sans autorisation implicite.
- Aucun changement des moteurs financiers.

## 3.0.48 — Environment Reproducibility & Release Hardening

- Correctif packaging : conservation du module Python imports et test de présence dans le ZIP.

- CI Windows/Linux Python 3.13/3.14, capture et réinstallation des dépendances résolues.
- Archive déterministe et contrôle des chemins sensibles renforcé.
- Les locks sont générés sur les plateformes cibles, non présumés validés.

## 3.0.47 — GitHub Release Readiness
- README de présentation et historique conservé dans docs.
- CI Windows/Linux, Python 3.11/3.12, tests, démonstration CLI et audit des dépendances.
- Extension contrôlée de la liste des fichiers archivables aux workflows et documents de publication.
- Contraintes de référence locales et procédure de verrouillage par plateforme.
- Checklist de publication et politique de sécurité.
- Aucun changement volontaire des calculs financiers.

## 3.0.46
Durcissement des archives et protection des cellules XLSX. Voir docs/SECURITY_AUDIT_v346.md.
