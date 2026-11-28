# Revue du projet

Dernière mise à jour : 29 novembre 2026. La revue a porté sur les consignes, les guides, le script, l'arborescence non privée, les métadonnées et les résumés des rapports. Le contenu des messages n'a pas été affiché ni envoyé à un service externe. Le fichier de correspondance privé n'a pas été ouvert.

## Arborescence examinée

```text
.
├── AGENTS.md                         Consignes et état factuel
├── CAHIER_PRODUIT_FR.md              Portée et parcours de l'application générique
├── CODEX_START_PROMPT.txt            Contexte de reprise en français
├── GUIDE_LOCAL_FR.md                 Parcours local et confidentialité
├── MEMORY.md                         Mémoire du projet
├── PROJECT_STATUS.md                 État courant et prochaine étape
├── README.md                         Présentation du projet
├── REVUE_PROJET_FR.md                Présente revue
├── .agents/skills/advanced-research-mastery/
│   └── SKILL.md                      Méthode de recherche et d'audit
├── entrees/                          Emplacement prévu pour les exports
├── outils/audit_takeout.py           Validation et présélection locales
├── rapports/                         Validation et résultats locaux ignorés
├── prive/                            Correspondance privée, non examinée
└── interface_web/
    ├── README.md                     Historique des maquettes
    └── versions/v0-maquette-initiale.html
```

Les noms des catégories et des champs CSV restent en anglais, car ils constituent le format de données contractuel du projet. Les explications et textes destinés à l'utilisateur sont en français.

## Problèmes relevés et corrections apportées

| Priorité | Constat | Mesure |
|---|---|---|
| Élevée | `AGENTS.md`, `MEMORY.md`, `PROJECT_STATUS.md`, `README.md` et le guide affirmaient qu'aucun MBOX n'avait été fourni. Un MBOX réel était présent, validé et présélectionné. | État corrigé dans les documents : 0 ZIP, 1 MBOX analysé, 2 609 lignes candidates, 67 domaines provisoires, 0 compte confirmé. |
| Élevée | Les rapports présentaient plusieurs milliers de lignes candidates et 67 domaines; ils pouvaient être pris à tort pour des comptes ou services découverts. | Les documents précisent que ce sont des indices et des domaines provisoires. Aucune conclusion de compte confirmé n'est rapportée. |
| Élevée | Dans le traitement futur d'un ZIP, le compteur de MBOX était augmenté à la fois au repérage et à la lecture. | Le compteur ne s'incrémente désormais qu'une fois par MBOX repéré. Le MBOX autonome déjà traité n'était pas affecté par ce doublon. |
| Élevée | Un signal lexical de création pouvait l'emporter sur des signaux simultanés de lettre d'information ou de notification; un accueil mêlé à une notification pouvait être classé trop favorablement. | Ces combinaisons sont désormais placées dans `REVIEW_REQUIRED`. Les correspondances textuelles restent à vérifier manuellement, car un texte cité ou un pied de page peut produire un signal trompeur. |
| Moyenne | Les pièces jointes et autres parties MIME non textuelles étaient ignorées sans compteur. | Les prochaines exécutions comptabiliseront séparément les pièces jointes et parties non textuelles écartées. Le contenu de ces pièces jointes n'est toujours pas lu. Le rapport du 24 novembre a été produit avant cette correction et ne contient donc pas ces compteurs. |
| Moyenne | Le regroupement automatique utilise le domaine d'expéditeur comme clé provisoire; plusieurs services peuvent partager un domaine et un même service peut avoir plusieurs domaines. | Cette limite est explicitée. La déduplication finale doit être faite après vérification humaine, en conservant toutes les preuves par boîte. |
| Moyenne | `first_evidence_date` est la première date candidate observée pour une clé de domaine, pas forcément la première preuve du service réel. | Les rapports et guides rappellent que cette date n'est pas une date d'inscription et que le regroupement est provisoire. |
| Moyenne | La validation conserve le chemin local complet de l'archive; le masquage des objets ne retire pas nécessairement les noms, téléphones ou autres renseignements personnels. | Les rapports sont exclus de Git et le guide avertit de ne pas partager les fichiers de validation ou les rapports sans vérification. `.gitignore` n'est pas une protection d'accès. |
| Faible | La maquette v0 affiche encore des compteurs à zéro. | Le fichier historique est conservé; son README précise que ces valeurs sont périmées et que l'état actuel est dans `PROJECT_STATUS.md`. |
| Élevée | Le script limitait les imports aux huit identifiants de l'audit initial. | La validation accepte maintenant des identifiants neutres `GMAIL_01`, `GMAIL_02`, etc. sans limite fixe; les comptes par boîte sont établis à partir des imports fournis. |
| Moyenne | Les documents présentaient le projet comme un audit unique de huit boîtes, alors que l'objectif devient une application réutilisable par différents utilisateurs. | Le README, les consignes et le guide distinguent désormais la portée générique de l'audit de référence existant. Un cahier fonctionnel décrit l'application locale visée. |

## État des résultats existants

Une source MBOX a été validée et lue localement. Le journal indique 2 860 messages lus, 251 messages sans signal ignorés, 2 609 lignes candidates, un remplacement de décodage et aucune erreur de traitement. Les classes comptent 69 `PROBABLE_ACCOUNT`, 2 115 `NEWSLETTER_ONLY`, 368 `SERVICE_NOTIFICATION`, 57 `REVIEW_REQUIRED`, 0 `CONFIRMED_ACCOUNT` et 0 `FALSE_POSITIVE`. Ces nombres portent sur les messages candidats de `GMAIL_01`; ils ne valent ni inventaire final ni validation humaine. La revue humaine n'a pas encore commencé.

La présélection couvre des messages candidats datés du 19 novembre 2022 au 24 novembre 2026. Elle n'applique aucun filtre automatique depuis 2020, ne décrit pas toute la boîte et ne permet pas d'inférer une date d'inscription. Les pièces jointes n'ont pas été analysées.

## Points restant à traiter

- Examiner manuellement les 57 éléments `REVIEW_REQUIRED` et vérifier aussi les autres lignes candidates avant toute conclusion.
- Dédupliquer les services réels entre les boîtes après normalisation prudente; ne pas assimiler un domaine à un service sans preuve.
- Recevoir et valider les autres exports. Aucun ZIP n'est reçu; un MBOX est fourni; le second export demandé reste non confirmé et six autres boîtes restent à exporter.
- Le dépôt GitHub est public. Les rapports détaillés, les archives et la correspondance privée restent ignorés et n'ont pas été publiés; les documents partagés exposent toutefois l'état agrégé de l'audit de référence.
- Aucune suite de tests n'a été exécutée pour les modifications de portée générique. Le changement des identifiants du script n'a pas été vérifié par une nouvelle analyse.

L'absence de courriel ne prouve pas l'absence d'un compte. Les archives originales restent inchangées; l'analyse existante a été réalisée localement.
