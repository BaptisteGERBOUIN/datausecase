# ADR-008 — Kafka et Spark Structured Streaming

**Statut :** acceptée

## Contexte

Les événements (commandes, paiements, mouvements d'entrepôt, clics) doivent être consommés par plusieurs lecteurs : alertes en temps réel, Data Lake, tableau de bord. Les alertes (fraude, rupture, entrepôt plein) demandent des fenêtres de temps et un état.

## Options

| Option | Forces | Faiblesses |
|---|---|---|
| **Kafka + Spark Structured Streaming** | Journal rejouable, plusieurs lecteurs indépendants ; fenêtres, filigrane, checkpoint | Plus lourd à faire tourner qu'un simple consommateur |
| RabbitMQ | Simple, bien pour des files de tâches | Un message lu disparaît : pas de relecture, pas de fenêtres |
| Kafka Streams (Java) ou Flink | Très bons pour le streaming | Autre langage ou autre outil à apprendre ; Spark sert déjà au batch |

## Décision

- Kafka 3.9 en mode KRaft, **3 brokers**, réplication 3, `min.insync.replicas=2`, `acks=all`. Un broker perdu : rien n'est perdu. Deux perdus : les écritures sont refusées (on choisit la cohérence plutôt que la disponibilité).
- Une enveloppe commune (`event_id`, `type`, `occurred_at`, `payload`) décrite par un schéma JSON par topic. La clé choisit la partition : `order_id`, `warehouse_id`.
- Spark en micro-lots d'une seconde ; fenêtres d'une minute sur l'heure de l'événement ; **filigrane de 2 minutes** (un événement en retard d'1 minute est compté, un retard de 10 minutes est ignoré).
- **Garantie :** la lecture est exactement-une-fois grâce au checkpoint. L'écriture des alertes dans Kafka est au-moins-une-fois, rendue sans effet par une clé d'alerte stable. Le Data Lake reçoit les événements en exactement-une-fois (checkpoint et écriture transactionnelle Delta).

## Conséquences

- Les trois brokers sont sur la même machine : cela démontre le quorum, pas une vraie tolérance aux pannes de machine.
- Les événements des commandes réelles sont publiés sans bloquer la commande : si Kafka est indisponible, ils sont perdus. Le pattern *outbox* résoudrait cette double écriture.
- Spark tourne en mode local sur un PC. Après un arrêt, la reprise prend 36 à 38 s pour une cible de 30 s.
