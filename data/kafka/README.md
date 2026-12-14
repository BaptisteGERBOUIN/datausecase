# Kafka

Trois brokers en mode KRaft (`kafka-1` à `kafka-3` dans `docker-compose.yml`). Chaque partition est copiée sur les 3 ; une écriture est acceptée si au moins 2 copies l'ont (`min.insync.replicas=2`, `acks=all`). Un broker arrêté : le flux continue. Deux arrêtés : les écritures sont refusées.

Adresses pour les conteneurs : `kafka-1:19092,kafka-2:19092,kafka-3:19092` ; pour le PC : `localhost:29092`, `29093`, `29094`.

Le job `kafka-init` crée les 5 topics, avec 3 partitions chacun : `orders.events`, `payments.events`, `stock.events`, `logistics.movements`, `clickstream`. Le contrat des messages est dans `contracts/events/`.

Lister les topics :

```
docker compose exec kafka-1 /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:19092 --list
```

Lire un topic :

```
docker compose exec kafka-1 /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:19092 --topic orders.events --from-beginning --property print.key=true --property print.partition=true
```
