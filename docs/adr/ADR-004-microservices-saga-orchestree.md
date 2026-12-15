# ADR-004 — Microservices et Saga orchestrée

**Statut :** acceptée

## Contexte

Une commande touche le catalogue, le stock et le paiement. Chacun a sa propre base : une transaction unique est impossible. Il faut un moyen de défaire les étapes déjà faites quand une étape suivante échoue (stock réservé, puis paiement refusé).

## Options

| Option | Forces | Faiblesses |
|---|---|---|
| Un seul service (monolithe) | Une transaction, simple | Un seul bloc à déployer et à faire monter en charge ; ne montre pas la résilience entre services |
| Saga par **chorégraphie** (chaque service réagit aux événements) | Pas de chef d'orchestre, couplage faible | Le déroulé est dispersé dans plusieurs services : difficile à suivre et à déboguer |
| **Saga orchestrée** par le service Commandes | Le déroulé est lisible à un seul endroit ; la compensation est explicite | Commandes connaît les autres services ; c'est un point de coordination |

## Décision

5 microservices (commandes, stock, paiement, catalogue, auth) et une Saga **orchestrée** par Commandes :

1. créer la commande (`en_attente`) ;
2. réserver le stock (tout ou rien, une transaction) ;
3. encaisser (refus au-dessus de 200 €) ;
4. si le paiement échoue : libérer le stock (compensation) et passer la commande en `paiement_echec`.

Pour que les rejeux soient sans danger, stock et paiement sont idempotents par `order_id`, et la création de commande par `Idempotency-Key`. Chaque appel entre services a un timeout, un retry avec backoff, un circuit breaker et un bulkhead. Si la compensation échoue, la commande passe en `compensation_en_attente` et un processus de reprise la rejoue.

## Conséquences

- On accepte une cohérence **à terme** : pendant la Saga, la commande est en attente.
- Limite assumée : un paiement accepté dont la réponse se perd trois fois demanderait un remboursement automatique.
- Deux exemplaires de Commandes tournent ; un verrou consultatif PostgreSQL garantit qu'un seul rejoue les commandes bloquées.
