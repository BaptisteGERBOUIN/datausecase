# API Gateway

Point d'entrée unique de l'UI et des clients. Outil à choisir (Kong, Traefik ou NGINX) → ADR.

- Routage `/v1/...` vers chaque service.
- Vérification du JWT (401 si absent ou expiré). Le 403 (rôle) est vérifié dans chaque service.
- Rate limiting.
