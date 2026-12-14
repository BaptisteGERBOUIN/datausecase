# Disponibilité et délai temps réel

Mesures du 14/12/2026, toute la plateforme sur un seul PC (24 cœurs).

## 1. Deux exemplaires du service Commandes

```
Kong ──► upstream orders ──► orders-service
                        └──► orders-service-2
```

- Kong répartit les appels et interroge `/health` des deux toutes les 2 s. Un exemplaire qui ne répond plus est écarté, puis repris à son retour.
- Catalogue appelle Commandes par le nom `orders`, partagé par les deux.
- La reprise des commandes bloquées tourne dans les deux exemplaires : un verrou PostgreSQL (`pg_try_advisory_lock`) garantit qu'un seul la fait à la fois.
- L'écran Observabilité affiche « 1 exemplaire sur 2 » en orange, et non « en panne ».

**Preuve :** `bash scripts/panne.sh` envoie des requêtes pendant 60 s, tue un exemplaire à 20 s et le relance à 45 s. Résultat : **47 réponses correctes, 0 en échec**.

**Ce qui reste unique** (si l'un tombe, il y a coupure) : Kong, PostgreSQL, MongoDB, les autres services, Spark, `dashboard-api`. En production : au moins deux exemplaires de chaque service, et une base répliquée.

## 2. Délai entre un événement et son affichage

Cible du sujet pour la logistique : événement vers écran, p95 sous 5 s.

`scripts/latence.py` envoie un mouvement d'entrepôt saturé et chronomètre l'arrivée de l'alerte, 40 fois, avec le générateur en marche :

```bash
docker compose --profile tools run -d --rm generator --duration 300
docker compose exec -T orders-service python - 40 1 < scripts/latence.py
```

| Réglage de Spark | Médiane | p95 jusqu'à l'alerte | p95 jusqu'à l'écran | Processeur de Spark |
|---|---|---|---|---|
| départ : toutes les 5 s, 4 cœurs, écran à 10 s | 12,2 s | 14,9 s | 22,7 s | non relevé |
| toutes les 1 s, 4 cœurs | 2,4 s | 14,1 s | 21,9 s | 0,4 cœur (relevé après la mesure) |
| **toutes les 1 s, 12 cœurs** | 3,4 s | **4,6 s** | **5,1 à 5,2 s (écran à 1 s)** | 4 à 6 cœurs |
| toutes les 0,5 s, 12 cœurs | 3,6 s | 4,4 s | 5,1 s | 4,9 cœurs |

Le délai jusqu'à l'écran est calculé : délai jusqu'à l'alerte plus l'attente du prochain rafraîchissement.

**Répétition avec la configuration retenue** (toutes les 1 s, 12 cœurs, écran à 1 s), deux mesures plus tard dans la soirée :

| Mesure | Médiane | p95 jusqu'à l'alerte | p95 jusqu'à l'écran |
|---|---|---|---|
| répétition 1 | 4,2 s | 5,4 s | 6,1 s |
| répétition 2 | 4,3 s | 5,5 s | 6,1 s |

**Ce qu'on a appris.**

- Déclencher plus souvent réduit la médiane, mais pas les cas lents : sept requêtes se partageaient 4 cœurs.
- Donner 12 cœurs supprime ces cas lents.
- Descendre à 0,5 s n'apporte plus rien.
- Retirer le dédoublonnage des alertes d'entrepôt et de stock n'a rien changé (4,5 s) : essai annulé.

**Bilan honnête.** Le délai a été divisé par environ 3, mais **la cible de 5 s à l'écran n'est pas tenue de façon fiable** : de 5,1 à 6,1 s à l'écran, de 4,4 à 5,5 s jusqu'à l'alerte selon les mesures. La cause de cette variation n'est pas identifiée. Pistes : lancer moins de requêtes Spark, et pousser les alertes vers le navigateur (WebSocket ou SSE) au lieu que l'écran les redemande.

**Coût.** La rapidité se paie en processeur : c'est pourquoi les autres écrans restent à 10 s.

La sonde crée de fausses alertes d'entrepôts numérotés à partir de 90000 : ne pas la lancer juste avant une démonstration.
