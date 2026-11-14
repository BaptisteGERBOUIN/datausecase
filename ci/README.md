# Intégration continue

Les tests se lancent à chaque commit.

- GitHub impose que le workflow soit dans `.github/workflows/` : il appellera les scripts de ce dossier.
- Étapes prévues : lint, `pytest` de chaque service, validation des contrats (`contracts/`), tests d'intégration.
- `integration/` : scénarios multi-services (ex. commande > 200 € ⇒ paiement refusé ⇒ stock identique avant/après).
