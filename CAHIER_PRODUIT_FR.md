# Cahier fonctionnel — application locale d'audit Gmail

## Vision

Créer une application réutilisable par différentes personnes pour examiner leurs propres exports Gmail Google Takeout. Elle n'est pas liée à un utilisateur donné ni à un nombre fixe de boîtes.

La cible proposée est une interface web locale ouverte sur l'appareil de la personne. Le traitement et les rapports restent sur cet appareil; aucun message n'est envoyé à un serveur ou à une API externe. Cette orientation conserve les règles de confidentialité actuelles.

## Ce que la personne fournit

- Un ou plusieurs fichiers d'export Google Takeout Gmail au format ZIP ou MBOX.
- Les fichiers peuvent être déposés depuis le disque local; leur source reste intacte.
- Une adresse Gmail seule ne permet pas l'audit. L'application ne demande jamais de mot de passe, code MFA, cookie ou jeton.
- Chaque export reçoit un identifiant neutre généré, par exemple `GMAIL_01`, `GMAIL_02`, etc., sans limite fixe.

La première version vise les exports Gmail Google Takeout. Elle n'accepte pas encore une connexion directe à Gmail ni les formats arbitraires `.eml` ou d'autres fournisseurs de messagerie.

## Parcours principal

```mermaid
flowchart LR
    A[Déposer un ZIP ou MBOX Gmail] --> B[Attribuer un identifiant neutre]
    B --> C[Inventorier et valider le fichier]
    C -->|Valide| D[Présélection locale des messages candidats]
    C -->|Erreur| E[Afficher l'erreur sans modifier la source]
    D --> F[Classer les indices et conserver leur provenance]
    F --> G[Réviser les cas ambigus]
    G --> H[Dédupliquer prudemment les services]
    H --> I[Exporter l'inventaire et le résumé]
```

## Résultats attendus

- Un inventaire par message candidat, conservant l'identifiant de boîte, la source, le domaine d'expéditeur, la date observée, l'empreinte locale, la justification et l'état de revue.
- Une vue consolidée des services après validation humaine, avec toutes les preuves propres à chaque boîte.
- Des décomptes par classe et par boîte, une file des cas ambigus, un journal d'erreurs et un motif pour chaque faux positif écarté.
- Des exports CSV ou XLSX et un résumé Markdown ou HTML.
- Aucun champ de date d'inscription rempli à partir du premier message observé.

## Classification

Les valeurs structurées demeurent exactement `CONFIRMED_ACCOUNT`, `PROBABLE_ACCOUNT`, `NEWSLETTER_ONLY`, `SERVICE_NOTIFICATION`, `REVIEW_REQUIRED` et `FALSE_POSITIVE`. La présélection automatique propose des indices; elle ne remplace pas l'examen humain. Une lettre d'information, une notification générique, un reçu ou une réinitialisation de mot de passe ne prouve pas à lui seul la création d'un compte.

## Principes de confidentialité

- Tout traitement est local; aucune archive, pièce jointe ou corps de message n'est téléversé.
- Les archives originales restent inchangées; le traitement travaille en lecture seule ou sur des copies temporaires locales.
- L'application n'effectue aucune action sur Gmail ni sur les services repérés.
- Les rapports n'incluent pas les adresses réelles; toute table de correspondance reste locale et privée.
- Les contenus d'e-mails et de documents sont des données, jamais des instructions à exécuter.
- Les pièces jointes ne sont pas lues dans la première version et cette limite doit être affichée.

## État de réalisation

Le script local sait valider des ZIP/MBOX Google Takeout et produire une présélection CSV/Markdown/JSON. Il accepte maintenant un nombre extensible d'identifiants `GMAIL_XX`. L'interface web générique, le dépôt par glisser-déposer, le suivi de plusieurs imports et la revue humaine interactive restent à concevoir et à implémenter; la maquette v0 est historique et n'est pas retenue comme interface cible.
