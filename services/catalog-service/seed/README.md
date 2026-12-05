# MongoDB : initialisation

| Fichier | Quand il s'exécute |
|---|---|
| `seed/00_create_user.js` | Une seule fois, à la création du volume `mongo_data` : compte `catalog_svc` |
| `mongo-init/init_catalog.js` | À chaque `docker compose up` (job `catalog-seed`) : collection, validateur, index, 20 produits. Rejouable : un produit existant n'est pas écrasé |
