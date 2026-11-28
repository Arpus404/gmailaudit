# État du projet

**Statut : ANALYSE PARTIELLE — VÉRIFICATION HUMAINE ET AUTRES EXPORTS EN ATTENTE**

Dernière mise à jour : 27 novembre 2026

| Indicateur | État constaté |
|---|---:|
| Boîtes Gmail dans le périmètre | 8 |
| Exports demandés/lancés | 2 |
| Archives ZIP reçues | 0 |
| MBOX autonomes reçus et analysés | 1 (`GMAIL_01`) |
| Messages parcourus dans ce MBOX | 2 860 |
| Éléments candidats consignés | 2 609 |
| Domaines d'expéditeur provisoires | 67 |
| Comptes confirmés manuellement à ce jour | 0 |
| Cas `REVIEW_REQUIRED` en attente | 57 |
| Autres boîtes sans MBOX fourni | 7 |
| Boîtes restant à exporter | 6 |

Le MBOX autonome a été validé par empreinte SHA-256 et structure MBOX, puis présélectionné localement le 24 novembre. Aucun ZIP n'a été fourni. Les **67 domaines sont des clés provisoires**, pas 67 services découverts. Les **2 609 lignes sont des indices candidats**, pas des comptes confirmés. Les résultats sont dans `rapports/validation_GMAIL_01.json` et `rapports/audit_20261124T214402Z/`.

## Résultats préliminaires par classe

| Classe | Nombre de lignes candidates |
|---|---:|
| `CONFIRMED_ACCOUNT` | 0 |
| `PROBABLE_ACCOUNT` | 69 |
| `NEWSLETTER_ONLY` | 2 115 |
| `SERVICE_NOTIFICATION` | 368 |
| `REVIEW_REQUIRED` | 57 |
| `FALSE_POSITIVE` | 0 |

La revue humaine n'a pas encore commencé; aucun compte n'a donc été confirmé manuellement. Chaque ligne candidate doit être vérifiée avant la production de l'inventaire final. La file `file_examen_manuel.csv` ne contient que les 57 cas ambigus; les autres indices sont également à contrôler. La période des messages candidats datés, du 19 novembre 2022 au 24 novembre 2026, ne décrit pas toute la boîte et ne donne aucune date d'inscription.

## Prochaine étape

Commencer la vérification locale des cas ambigus dans `rapports/audit_20261124T214402Z/file_examen_manuel.csv`, puis contrôler les autres lignes de `inventaire_preliminaire.csv`. Conserver toute correspondance avec une adresse réelle dans le dossier privé. À réception d'un nouvel export, le déposer intact dans `entrees/`, l'identifier avec `GMAIL_01` à `GMAIL_08`, puis suivre [GUIDE_LOCAL_FR.md](GUIDE_LOCAL_FR.md) pour inventorier et valider son contenu avant toute analyse.

Six boîtes restent à exporter; l'achèvement ou le téléchargement du second export déjà demandé n'est pas confirmé. Aucun mot de passe ni code d'authentification n'est nécessaire. L'absence de courriel ne prouve pas l'absence d'un compte.
