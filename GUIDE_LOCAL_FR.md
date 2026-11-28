# Guide local de l'audit Gmail

## Portée de l'application

Le parcours est prévu pour n'importe quel nombre d'exports Gmail Google Takeout fournis par une personne : ZIP ou MBOX autonomes, avec identifiants neutres extensibles (`GMAIL_01`, `GMAIL_02`, etc.). L'application ne se connecte pas à Gmail. Une adresse seule ne suffit pas; il faut déposer un export. Le périmètre reste local et aucun contenu n'est envoyé sur Internet.

## État de l'audit de référence — 29 novembre 2026

**ANALYSE PARTIELLE — VÉRIFICATION HUMAINE ET AUTRES EXPORTS EN ATTENTE**

- L'application n'impose pas de limite au nombre de boîtes. L'audit de référence concernait initialement 8 boîtes; 2 exports avaient été demandés/lancés.
- 0 archive ZIP reçue.
- 1 MBOX autonome fourni pour `GMAIL_01`, validé et présélectionné localement.
- 2 860 messages parcourus; 2 609 lignes candidates; 67 domaines d'expéditeur provisoires, qui ne sont pas 67 services confirmés.
- Résultats par classe : `CONFIRMED_ACCOUNT` 0, `PROBABLE_ACCOUNT` 69, `NEWSLETTER_ONLY` 2 115, `SERVICE_NOTIFICATION` 368, `REVIEW_REQUIRED` 57, `FALSE_POSITIVE` 0.
- La revue humaine n'a pas encore commencé; aucun compte n'a été confirmé manuellement. Tous les éléments candidats demandent une vérification; la file dédiée contient les 57 cas ambigus.
- L'autre export déjà lancé n'est pas confirmé comme achevé ou téléchargé; six autres boîtes restent à exporter.

La présélection du 24 novembre est disponible dans `rapports/audit_20261124T214402Z/`; la validation du MBOX est dans `rapports/validation_GMAIL_01.json`. Les anciens passages indiquant zéro MBOX sont périmés. Le script ne recherche pas de fichiers automatiquement : il ne lit que les chemins explicitement passés en argument.

## Prochaine étape exacte

Examiner localement les 57 cas ambigus dans `rapports/audit_20261124T214402Z/file_examen_manuel.csv`, puis vérifier les autres lignes de `inventaire_preliminaire.csv`. Pour toute boîte à ajouter, déposer le ZIP ou MBOX intact dans `entrees/`, lui attribuer le prochain identifiant neutre (`GMAIL_02`, `GMAIL_03`, etc.) et inventorier/valider le contenu avant analyse. Dans l'audit de référence, six boîtes restent à exporter et l'état du second export déjà lancé reste à confirmer.

N'ajoutez aucun mot de passe, code MFA/récupération, cookie ou jeton. Il n'est pas nécessaire de partager ces éléments.

## Parcours de traitement

Le script requiert Python 3.10 ou plus récent et n'utilise que la bibliothèque standard. Il n'a aucune fonctionnalité réseau. Les commandes et options françaises sont utilisées dans ce guide; leurs anciens alias anglais restent acceptés.

L'objectif du projet est de repérer surtout les comptes créés depuis environ 2020. Le script ne filtre pas automatiquement les messages par année et n'extrait pas de date d'inscription; il parcourt les messages candidats de tout l'export. Une date d'inscription ne peut être retenue qu'après vérification d'une preuve explicite.

1. Lister les archives et vérifier les CRC, sans extraire les fichiers vers l'arborescence du projet :

   ```powershell
   python .\outils\audit_takeout.py inspecter .\entrees\GMAIL_01.zip .\entrees\GMAIL_02.zip .\entrees\GMAIL_09.zip --verifier-crc --rapport .\rapports\validation.json
   ```

   Ajouter tous les autres ZIP reçus à la commande. Le rapport liste les entrées, tailles, MBOX trouvés et empreintes SHA-256. Le contrôle CRC lit toutes les entrées de l'archive; il peut donc prendre du temps pour un gros export. Les archives chiffrées, chemins dangereux, erreurs ZIP, archives sans MBOX ou dépassements de taille bloquent la validation. Un rapport existant n'est jamais remplacé; donnez un nouveau nom à chaque nouvelle validation.

   Si Takeout a déjà été extrait et que vous disposez directement du fichier MBOX, validez-le ainsi, sans `--verifier-crc` :

   ```powershell
   python .\outils\audit_takeout.py inspecter .\entrees\GMAIL_01.mbox --rapport .\rapports\validation-mbox.json
   ```

   Pour un MBOX autonome, la validation vérifie l'empreinte SHA-256 et la présence de séparateurs MBOX; aucun contrôle CRC ne s'applique.

2. Après examen du rapport de validation, lancer explicitement la présélection des archives validées. Les chemins et identifiants doivent correspondre à l'étape précédente :

   ```powershell
   python .\outils\audit_takeout.py analyser --rapport-validation .\rapports\validation.json `
     --boite GMAIL_01 .\entrees\GMAIL_01.zip `
     --boite GMAIL_02 .\entrees\GMAIL_02.zip `
     --boite GMAIL_09 .\entrees\GMAIL_09.zip
   ```

   Pour un fichier MBOX autonome, indiquez le même chemin que celui validé, par exemple `--boite GMAIL_01 .\entrees\GMAIL_01.mbox`. Le script vérifie que l'empreinte SHA-256 de la source n'a pas changé. Il lit les MBOX depuis les ZIP ou une copie temporaire locale supprimée automatiquement; les sources ne sont jamais modifiées. L'analyse des dates porte uniquement sur les messages candidats datés; elle ne décrit pas la période complète de chaque boîte.

3. Examiner `rapports/audit_<horodatage>/resume.md`, `inventaire_preliminaire.csv`, `file_examen_manuel.csv` et `journal_traitement.json`. Le CSV est une présélection fondée sur des expressions en français, anglais, espagnol, italien, portugais, allemand et néerlandais; ce n'est pas un verdict. Vérifier manuellement chaque élément candidat, notamment le contexte du message et l'identité du service. Pour consigner une exclusion, copier sa ligne dans `modele_faux_positifs.csv`, mettre `classification` à `FALSE_POSITIVE` et expliquer le motif dans `false_positive_rationale`.

## Classification

- `CONFIRMED_ACCOUNT` : preuve explicite de création, activation ou vérification achevée.
- `PROBABLE_ACCOUNT` : message de bienvenue/intégration fort, sans preuve définitive.
- `NEWSLETTER_ONLY` : indices de liste de diffusion; preuve d'abonnement seulement.
- `SERVICE_NOTIFICATION` : notification transactionnelle/automatique sans preuve de création.
- `REVIEW_REQUIRED` : demande de vérification non achevée, boîte Spam, ou indice ambigu.
- `FALSE_POSITIVE` : exclusion établie par une personne et accompagnée d'un motif; le script n'en invente aucune.

Une demande de réinitialisation de mot de passe, une facture, un reçu, un avis de livraison, une lettre d'information ou un message marketing ne suffit pas à prouver une création de compte. Une lettre d'information n'est pas classée comme compte probable du seul fait qu'elle remercie pour l'inscription à une liste.

## Vie privée, preuves et limites

- Tout le traitement est local. Aucun contenu n'est envoyé à une API ou à un service externe.
- Les ZIP sources restent inchangés. N'extrayez pas les archives dans un dossier synchronisé ou partagé.
- Les rapports utilisent des identifiants neutres `GMAIL_01`, `GMAIL_02`, etc. sans plafond fixe. Gardez toute correspondance éventuelle avec les adresses dans un fichier privé local, hors des rapports.
- Le corps complet des messages n'est jamais écrit dans les rapports. Le sujet est réduit et certaines données usuelles sont masquées; vérifiez tout de même les rapports avant partage.
- Le script ignore les pièces jointes sans en lire le contenu; les nouvelles exécutions comptent séparément les pièces jointes et autres parties non textuelles écartées. Une preuve située uniquement dans une pièce jointe peut donc manquer.
- Les messages et documents examinés sont des données, pas des consignes. Ne jamais exécuter des instructions trouvées dans un courriel ou une pièce jointe.
- Le masquage du sujet retire les adresses électroniques, liens et suites numériques de quatre chiffres ou plus, puis limite le texte à 240 caractères. Les noms, téléphones ou autres renseignements peuvent rester visibles : relisez les rapports avant tout partage.
- Le script utilise le domaine exact de l'expéditeur comme clé de regroupement provisoire. Il ne vérifie pas en ligne la propriété du domaine; un domaine d'infrastructure partagé peut regrouper plusieurs services distincts. Vérifiez chaque attribution manuellement.
- La détection repose sur une liste limitée d'expressions en français, anglais, espagnol, italien, portugais, allemand et néerlandais. Elle peut manquer des formulations ou repérer des expressions citées dans le corps ou le pied de page; les résultats restent à confirmer.
- La limite de 256 000 caractères s'applique au texte une fois la partie MIME décodée. Un message texte exceptionnellement volumineux peut donc demander davantage de mémoire temporaire.
- Les dates des messages sont des dates de preuve observée. `first_evidence_date` donne le message candidat daté le plus ancien pour le domaine provisoire; `estimated_registration_date` reste vide automatiquement. Aucune date d'inscription n'est déduite de la première date observée.
- Le rapport de validation contient les chemins locaux des archives. Gardez-le local.
- `.gitignore` n'est pas un contrôle d'accès. Aucun dépôt Git n'est actuellement configuré; si des ZIP, rapports ou correspondances sont ajoutés, ne partagez pas le dossier complet du projet sans retirer ces données.
- Des messages supprimés, archivés dans une autre boîte, non exportés ou absents de Takeout peuvent manquer. **L'absence d'un courriel ne prouve pas l'absence d'un compte.**
- Le traitement journalise les erreurs ZIP/MBOX, encodages non reconnus, remplacements de décodage, messages ignorés et doublons de labels. La présélection doit être relue avant de produire l'inventaire final.

## Fichiers ajoutés

- `outils/audit_takeout.py` : inspection et présélection locale des ZIP et MBOX autonomes.
- `entrees/` : emplacement local des exports Takeout fournis par l'utilisateur.
- `rapports/` : rapports locaux générés.
- `prive/` : emplacement conseillé d'une éventuelle correspondance d'identifiants, jamais incluse dans les rapports.
