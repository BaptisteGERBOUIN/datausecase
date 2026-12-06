# API Gateway

Point d'entrée unique de l'UI et des clients : **Kong** en mode DB-less, port 8000 (administration locale sur 8100).

- `kong.template.yml` : routes `/v1/...` vers chaque service, plugin JWT sur chaque route protégée (401), limite de 100 appels par minute et par IP (429).
- `/v1/auth/login` et `/v1/auth/refresh` restent publics.
- Le 403 (rôle) est vérifié dans chaque service.
- Le secret de signature n'est pas dans ce fichier : `__JWT_SECRET__` est remplacé au démarrage par la valeur du `.env` (voir `docker-compose.yml`).
