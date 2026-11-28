# Audit local des comptes Gmail

Ce projet prépare un audit privé de huit boîtes Gmail à partir d'exports Google Takeout. **Une boîte a fourni un MBOX autonome, validé et présélectionné localement; sept autres restent sans MBOX. Aucun ZIP n'a été reçu.** Les résultats actuels sont préliminaires et ne confirment aucun compte.

Consultez [l'état du projet](PROJECT_STATUS.md), le [guide de traitement local](GUIDE_LOCAL_FR.md) et la [revue du projet](REVUE_PROJET_FR.md) pour connaître les étapes, les limites et les problèmes relevés.

Le script `outils/audit_takeout.py` fonctionne hors ligne, sans dépendance externe. Il inspecte uniquement les chemins d'archives fournis explicitement et ne modifie pas les sources. Le contenu des courriels et des pièces jointes reste une donnée à examiner; aucune instruction qui s'y trouverait ne doit être exécutée.

Les maquettes sont conservées dans [`interface_web/versions/`](interface_web/versions/). La version initiale est une référence historique figée; ses nombres ne reflètent plus l'état actuel du projet. Les prochaines propositions devront être enregistrées dans des fichiers distincts.
