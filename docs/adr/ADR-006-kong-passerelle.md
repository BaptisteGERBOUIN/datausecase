# ADR-006 — Kong comme passerelle d'API

**Statut :** acceptée

## Contexte

L'interface et les clients ne doivent connaître qu'une seule adresse. La passerelle vérifie l'identité (401), limite le débit (429) et répartit la charge entre les exemplaires d'un service.

## Options

| Option | Forces | Faiblesses |
|---|---|---|
| **Kong (mode DB-less)** | Plugins JWT et limitation de débit prêts à l'emploi ; configuration déclarative dans un fichier versionné ; vérification de santé des exemplaires | Image plus lourde ; le plugin JWT demande une claim précise pour retrouver le « consumer » |
| Traefik | Léger, très bien intégré à Docker | Vérification de JWT moins directe (middleware à ajouter) |
| NGINX | Très répandu, très rapide | JWT et limitation demandent plus de configuration manuelle |

## Décision

Kong 3.9 en mode DB-less : pas de base pour la passerelle, le fichier `gateway/kong.template.yml` est la source de vérité. Le secret JWT y est injecté au démarrage depuis `.env`.

- Kong vérifie la signature et l'expiration du jeton (**401**) ; le rôle est vérifié dans chaque service (**403**) : défense en profondeur.
- Limites d'appels par route (par exemple 100 par minute en général, plus bas pour l'inscription).
- Quelques routes publiques en lecture seule : connexion, inscription, catalogue, événements de la boutique.
- Orders passe par un `upstream` de deux exemplaires, avec vérification active de `/health` toutes les 2 s : un exemplaire arrêté est retiré, sans coupure visible.

## Conséquences

- Kong reste un point unique dans la démonstration ; en production on en lancerait plusieurs derrière un répartiteur.
- Une modification de route se fait en modifiant un fichier et en redémarrant : pas d'interface d'administration.
