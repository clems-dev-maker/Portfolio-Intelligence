# Architecture

```mermaid
flowchart TD
  A[CSV transactions et PDF valeur nette] --> B[Imports et contrôles]
  B --> C[Positions et rapprochement]
  C --> D[Analytics et performance]
  C --> E[Risque et look-through]
  D --> F[Rapports Excel et PDF]
  E --> F
  C --> G[Dividendes et Monte Carlo]
  G --> F
  B --> H[Interface PySide6 / CLI]
  F --> H
  I[Observations Private Markets et Credit Risk] --> H
```

Schéma conceptuel, pas un graphe exact des appels. Les observations indépendantes ne sont pas ajoutées à la valorisation globale. Le mode démonstration isole les exports.
