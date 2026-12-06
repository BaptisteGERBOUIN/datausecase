# Générateur de trafic

Producteur Kafka qui simule le trafic de la boutique : clics, commandes, paiements (certains refusés), mouvements d'entrepôt, livraisons. Les événements ont `source = "generator"` et des numéros de commande à partir de 1 000 000.

| Mode | Commandes par seconde | Paiements refusés | Arrivages |
|---|---|---|---|
| `normal` | 2 | 5 % | rares |
| `rush` (Black Friday) | 20 | 25 % | fréquents (les entrepôts se remplissent) |

```
docker compose run --rm generator --mode normal --duration 30
docker compose run --rm generator --mode rush --duration 30
```

Pour le scénario du watermark (événement en retard) : `--late-rate 0.2 --late-minutes 10` antidate de 10 minutes les événements de 20 % des commandes (leur `occurred_at` est ancien alors qu'ils arrivent maintenant).

Au démarrage, le générateur lit le stock réel dans stock-service (`GET /v1/inventory/{id}`, avec la clé d'API du compte technique) pour partir des mêmes quantités que la base. Si Stock est injoignable, il utilise des valeurs par défaut et l'écrit dans les logs. À la fin, il affiche le nombre de messages **livrés** et **en échec** (accusé de réception de Kafka), pas seulement ceux qu'il a tenté d'envoyer.

Sans `--duration`, il tourne sans fin (`docker compose stop generator` pour l'arrêter). `--seed 42` rend le trafic reproductible.

Tests : `python -m pytest` dans ce dossier (les événements sont vérifiés contre `contracts/events/`).
