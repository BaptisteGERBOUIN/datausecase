# ADR-005 — Python, FastAPI et Strawberry

**Statut :** acceptée

## Contexte

Le groupe maîtrise Python (formation Data Science) et débute en microservices. Le sujet demande des API REST et GraphQL, contract-first, avec validation des entrées.

## Options

| Option | Forces | Faiblesses |
|---|---|---|
| **Python + FastAPI** | Langage connu, validation Pydantic, documentation OpenAPI générée, asynchrone, peu de code | Moins rapide que Java ou Go à charge très élevée |
| Java + Spring Boot | Très répandu en entreprise, structure en couches claire | Plus verbeux, nouvelle langue à apprendre |
| Node.js + Express | Rapide à démarrer | Moins de validation native, typage à ajouter |

Pour GraphQL : **Strawberry** (typé, intégré à FastAPI) contre Graphene (plus ancien, moins typé).

## Décision

FastAPI pour les cinq services REST, Strawberry pour le GraphQL du catalogue. Les couches sont les mêmes partout : `routers` (HTTP), `services` (règles métier), `repositories` (SQL), `schemas` (Pydantic, la forme du contrat).

- **Contract-first** : OpenAPI et GraphQL sont écrits avant le code, versionnés dans `contracts/`, et un test vérifie que le code s'y conforme. `response_model` valide aussi chaque réponse.
- Les erreurs ont une forme unique `{code, message}`.
- Tous les services partagent les mêmes conventions : `/v1`, `/health`, logs JSON, métriques.

## Conséquences

- Un seul langage pour les services, Spark (PySpark) et l'interface : le groupe comprend tout le code.
- Le GraphQL public du catalogue limite le nombre d'alias par requête pour éviter les requêtes coûteuses.
- Si la charge l'exigeait, un service pourrait être réécrit dans un autre langage sans toucher aux autres : le contrat suffit.
