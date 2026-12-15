# ADR-011 — Observabilité : Prometheus, Grafana, OpenTelemetry

**Statut :** acceptée

## Contexte

Avec cinq services, des brokers et Spark, une panne doit se voir tout de suite et se localiser. Le jury demande de provoquer une panne en direct et de montrer la réaction.

## Options

| Option | Forces | Faiblesses |
|---|---|---|
| **Prometheus + Grafana + OpenTelemetry + Jaeger** | Standards ouverts, tout en conteneurs, gratuits ; métriques, traces et logs complémentaires | Quatre composants à configurer |
| Solution tout-en-un hébergée (Datadog) | Simple à brancher | Payante, hors du démarrage en une commande |
| Seulement des logs | Rien à installer | Pas de vue d'ensemble, pas d'alerte, pas de trace entre services |

## Décision

- **Métriques :** chaque service expose les mêmes noms de métriques ; Prometheus les collecte toutes les 5 secondes (les deux exemplaires d'orders sont cibles séparées) ; Grafana affiche un tableau de bord « Market - observabilité » organisé en rangées par rôle (exploitation, flux temps réel pour l'admin et la logistique, paiement, analystes, catalogue), avec au moins deux indicateurs chacune.
- **Alertes :** un service arrêté est signalé en 10 s ; un circuit ouvert est visible sur `/health`.
- **Traces :** OpenTelemetry suit une commande à travers quatre services, visible dans Jaeger.
- **Logs :** JSON, avec l'identifiant de trace, sans donnée personnelle.

- **Dans l'application :** le tableau Grafana est intégré (iframe) dans l'onglet Observabilité. Pour cela, Grafana autorise l'intégration et un accès anonyme **en lecture seule** (rôle Viewer) ; la modification reste réservée au compte `admin` de Grafana.

## Conséquences

- Compromis de sécurité : le tableau Grafana est lisible sans mot de passe par quiconque atteint le port 3000, alors que l'onglet de l'application est réservé au personnel. Il ne contient que des métriques techniques, aucune donnée client. En production : Grafana derrière la passerelle, avec authentification par jeton.

- En rush à environ 400 messages par seconde, le retard Kafka dépasse la cible de 1 000 messages sur un seul PC : pour aller plus loin il faudrait un cluster Spark.
- La page de santé de l'interface indique « 1 exemplaire sur 2 » quand un exemplaire d'un service est arrêté.
