# État du projet

## Orientation produit

**Application locale d'audit Gmail, réutilisable par différents utilisateurs et sans limite fixe de boîtes.** Elle reçoit des exports Google Takeout ZIP/MBOX déposés localement; elle ne demande pas de connexion Gmail et ne transmet pas de contenu à l'extérieur.

Le moteur en ligne de commande accepte désormais des identifiants extensibles comme `GMAIL_01`, `GMAIL_02`, etc. Une interface web locale générique, l'import interactif, le suivi de plusieurs dossiers et la validation humaine dans l'interface restent à concevoir.

Dernière mise à jour : 29 novembre 2026

## Audit de référence actuel

| Indicateur | État constaté |
|---|---:|
| Exports ZIP fournis | 0 |
| MBOX autonomes fournis et analysés | 1 (`GMAIL_01`) |
| Messages parcourus dans ce MBOX | 2 860 |
| Éléments candidats consignés | 2 609 |
| Domaines d'expéditeur provisoires | 67 |
| Comptes confirmés manuellement | 0 à ce jour |
| Cas `REVIEW_REQUIRED` | 57 |
| Résultats préliminaires vérifiés par une personne | 0 |

Ces chiffres décrivent un audit de référence lié au premier usage du projet; ils ne limitent pas l'application à huit boîtes ni à un seul utilisateur. La présélection date du 24 novembre 2026. Les domaines sont des clés provisoires et les lignes sont des indices, pas des comptes découverts. La revue humaine n'a pas commencé.

## Résultats de la présélection de référence

| Classe | Nombre de lignes candidates |
|---|---:|
| `CONFIRMED_ACCOUNT` | 0 |
| `PROBABLE_ACCOUNT` | 69 |
| `NEWSLETTER_ONLY` | 2 115 |
| `SERVICE_NOTIFICATION` | 368 |
| `REVIEW_REQUIRED` | 57 |
| `FALSE_POSITIVE` | 0 |

Les 57 cas ambigus figurent dans `rapports/audit_20261124T214402Z/file_examen_manuel.csv`; toutes les autres lignes de `inventaire_preliminaire.csv` nécessitent aussi une revue avant toute conclusion. Les rapports détaillés et la correspondance privée restent exclus du dépôt GitHub.

## Prochaine étape

Pour l'audit de référence, examiner localement la file des 57 cas ambigus puis les autres indices. Pour l'application générique, continuer la conception de l'interface locale afin que toute personne puisse déposer un ou plusieurs exports Takeout, les valider, les réviser et exporter ses résultats. À réception d'un autre export, garder la source intacte, l'identifier avec le prochain identifiant neutre et la valider avant analyse.

Six boîtes restent à exporter dans l'audit de référence et l'achèvement du second export déjà lancé n'est pas confirmé. L'absence de courriel ne prouve pas l'absence d'un compte.
