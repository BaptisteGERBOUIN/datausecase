# Kafka

Un seul broker en mode KRaft (service `kafka` de `docker-compose.yml`). Adresse pour les conteneurs : `kafka:19092` ; pour le PC : `localhost:9092`.

Le job `kafka-init` crée les 5 topics, avec 3 partitions chacun : `orders.events`, `payments.events`, `stock.events`, `logistics.movements`, `clickstream`. Le contrat des messages est dans `contracts/events/`.

Lister les topics :

```
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:19092 --list
```

Lire un topic :

```
docker compose exec kafka /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:19092 --topic orders.events --from-beginning --property print.key=true --property print.partition=true
```
