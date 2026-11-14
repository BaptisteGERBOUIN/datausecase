# Données du catalogue (MongoDB)

Remplace `alembic/` pour ce service : MongoDB n'a pas de schéma figé.

À écrire :
- `init.js` : collection `catalog`, validateur JSON Schema (champs communs obligatoires), index unique sur `product_id`.
- `products.json` : 20 à 30 accessoires high-tech (casques, enceintes, claviers, souris, chargeurs, câbles),
  dont 3 ou 4 à plus de 200 € ; `attributes` propres à chaque catégorie. Prix en centimes.

Voir `docs/architecture/saga-batch-streaming.md` pour le calibrage des données de démo.
