# Intégration continue

Le workflow `.github/workflows/ci.yml` tourne à chaque envoi sur GitHub.

| Job | Ce qu'il vérifie |
|---|---|
| Analyse du code et contrats | `ruff` (erreurs réelles, pas la mise en forme) et validité des contrats OpenAPI, GraphQL et événements |
| Tests | `pytest` de chaque service, de `dashboard-api`, du générateur et de l'interface |
| Tests Spark | calculs en continu et règles du Data Lake, dans leurs images |
| Parcours complet et pannes | la plateforme est démarrée de zéro, puis testée par la gateway |

Les secrets de la CI sont tirés au hasard à chaque exécution par `env_ci.sh`, à partir de `.env.example`. Aucun secret n'est enregistré dans le dépôt ni dans GitHub.

## Lancer les tests d'intégration chez soi

La plateforme doit être démarrée.

```bash
pip install -r ci/requirements.txt
python -m pytest ci/integration -v -m "not panne"   # parcours de bout en bout
python -m pytest ci/integration -v -s -m panne      # arrête puis relance des conteneurs
```

| Scénario de panne | Ce qu'on attend |
|---|---|
| Paiement arrêté | commandes en échec, stock rendu, circuit ouvert |
| Spark arrêté puis relancé | l'alerte manquée est retrouvée |
| Un broker Kafka en moins | la commande passe et l'alerte arrive |
| Un exemplaire de Commandes tué (`scripts/panne.sh`) | aucune requête en échec |

Ces tests créent des comptes et des commandes d'essai dans la base. Le stock qu'ils modifient est remis à sa valeur de départ.
