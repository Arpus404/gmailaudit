# Application locale d'audit Gmail

Ce projet devient un outil réutilisable par différents utilisateurs. Il permet de déposer un ou plusieurs exports Google Takeout Gmail (ZIP ou MBOX), de les valider et de présélectionner localement des preuves de comptes, abonnements et notifications. Le nombre de boîtes n'est pas limité à huit.

L'application ne se connecte pas à Gmail : il faut fournir un export Takeout. Aucun mot de passe ni code d'authentification n'est demandé. Le traitement reste local et aucun contenu de courriel n'est transmis à une API ou à un service externe.

Le dossier contient le moteur local de présélection et son guide. La revue humaine reste nécessaire avant toute conclusion. Le [cahier fonctionnel](CAHIER_PRODUIT_FR.md) décrit le comportement général souhaité; le [statut](PROJECT_STATUS.md) distingue cette portée générique de l'audit de référence déjà commencé.

Le script `outils/audit_takeout.py` accepte les identifiants neutres `GMAIL_01`, `GMAIL_02`, etc. sans plafond fixe. Les rapports structurés conservent les codes de classe et les champs anglais requis pour rester compatibles avec le format d'inventaire.

Les maquettes sont archivées dans [`interface_web/versions/`](interface_web/versions/). La première est une référence historique, limitée à l'ancien scénario de huit boîtes; elle ne représente pas l'interface générique à construire.
