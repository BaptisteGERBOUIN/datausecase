# ADR-010 — Batch et streaming : quels rôles ont besoin du temps réel

**Statut :** acceptée

## Contexte

Le temps réel coûte cher en complexité (état, mémoire, reprise). Tous les utilisateurs n'en ont pas besoin. Le reporting en J+1 est justement le défaut reproché à l'existant.

## Options

| Option | Forces | Faiblesses |
|---|---|---|
| Tout en streaming | Une seule logique, tout est frais | Coûteux et fragile pour des besoins qui n'en demandent pas tant |
| Tout en batch | Simple | Alertes trop tardives pour la fraude et la logistique |
| **Les deux, selon le besoin** (architecture Lambda) | Chaque rôle a la fraîcheur dont il a besoin | Deux chemins de calcul à maintenir |
| Tout par le journal Kafka (architecture Kappa) | Un seul chemin, l'historique s'obtient en rejouant le journal | Kafka ne garde que 24 h ; le lac lit aussi l'état des bases |

## Décision

| Rôle | Adéquation au temps réel | Cible | Mécanisme |
|---|---|---|---|
| service_account (paiement, fraude) | Très forte | p99 < 2 s | Alerte Spark sur 5 refus d'un même client en 1 minute |
| admin (exploitation) | Forte | retard Kafka < 1 000, alerte < 10 s | Métriques Prometheus et Grafana |
| logistics (stock, entrepôts) | Forte | événement → écran p95 < 5 s | Alertes de rupture et d'entrepôt > 90 % |
| analyst (BI) | Moyenne | fraîcheur < 60 s | Résultats du lac lus à la demande |
| catalog_manager | Faible | prix pris en compte < 1 min | API classique, pas de streaming |

- Le **streaming** (Spark Structured Streaming) sert la fraude, la logistique et l'exploitation.
- Le **batch** (Spark sur le Data Lake) sert l'analyse et le reporting : agrégats par jour, par catégorie, top produits.
- C'est une architecture **Lambda** : un chemin rapide (streaming sur Kafka) pour l'alerte, un chemin lent (batch sur les bases et les événements) pour l'historique et l'analyse. Pas Kappa, car Kafka ne garde que 24 h et l'historique complet vient du lac.
- Le responsable catalogue n'a besoin d'aucun des deux : une API REST suffit.

## Conséquences

- Résultats mesurés : de l'événement à l'alerte, p95 de 14,9 s ramené à 4,4–5,5 s ; de l'événement à l'écran, 5,1 à 6,1 s. La cible de 5 s à l'écran n'est pas tenue de façon fiable.
- Les chiffres du jour affichés viennent du flux, donc incluent le trafic simulé ; la liste des commandes ne montre que les vraies.
- Limite de Lambda assumée : certains indicateurs sont calculés deux fois, en streaming (chiffres du jour) et en batch (lac). Le même nom doit donner le même sens dans les deux, d'où les contrats d'événements communs.
