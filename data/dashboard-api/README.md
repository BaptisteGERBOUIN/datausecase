# dashboard-api (port 8006)

Prépare les données des écrans. Contrat : `contracts/openapi/dashboard-api.yaml`.

| Source | Ce qui en vient |
|---|---|
| Topic `metrics.orders` | commandes, chiffre d'affaires et panier moyen du jour, commandes par heure |
| Topic `alerts` | alertes en direct |
| `stock-service` et `catalog-service` (jeton de l'utilisateur) | stock restant, entrepôts, noms des produits |
| Data Lake (compte en lecture seule) | remplissage et mouvements par jour |
| Prometheus | santé de la plateforme |

Les chiffres du jour additionnent les fenêtres d'une minute qui commencent à la minute pile : les fenêtres glissent toutes les 10 secondes, toutes les additionner compterait chaque commande six fois. « Le jour » est celui de Paris.

Rien n'est enregistré : au redémarrage, l'état est reconstruit en relisant les topics (Kafka garde 24 heures).
