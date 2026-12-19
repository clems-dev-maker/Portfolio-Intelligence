# Sécurité

Ne jamais publier de transactions personnelles, rapports réels, secrets ou documents de courtier. Signaler les vulnérabilités au mainteneur par un canal privé convenu avec lui ; ne pas joindre de données personnelles à une issue publique. Aucun canal public dédié ni délai de réponse n’est encore défini.

L’audit ZIP est heuristique, pas une garantie. Les CSV sont bruts : importer les champs comme texte dans les tableurs. Le mode fictif repose sur des marqueurs conventionnels. Voir docs/SECURITY_AUDIT_v346.md et docs/RELEASE_CHECKLIST.md.

À partir de la v3.0.54, les deux fichiers locaux `private_data/legacy_catalog.json` et `private_data/legacy_heuristics.json` doivent rester privés, tout comme l'archive historique nécessaire à leur migration. Ne pas publier les captures qui les montrent. Les règles génériques publiques ne remplacent pas une revue documentaire.


**Accès réseau facultatif.** La récupération explicite des cours API transmet les tickers et codes de devises au fournisseur de cours Yahoo Finance ; les requêtes ne contiennent pas le CSV de transactions ni les quantités, montants ou rapports. Ne pas utiliser cette récupération pour un usage strictement local ; importer des cours locaux. Le fournisseur peut associer les requêtes aux informations de connexion. L'analyse de l'application ne couvre pas la confidentialité du fournisseur, des extensions de l'éditeur ou des services cloud. Les fichiers privés sont stockés localement en clair : contrôler l'accès au poste et aux sauvegardes.

**Audits indépendants.** La v3.0.54.1 permet de contrôler l'archive et le manifeste sans charger les configurations privées. Vérifier toujours les contenus autorisés, même lorsque le résultat est conforme.
