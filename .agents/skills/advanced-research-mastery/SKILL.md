---
name: advanced-research-mastery
description: Recherche approfondie fondée sur les preuves, opérateurs de recherche, vérification des sources, recoupement, OSINT juridique et enquête respectueuse de la vie privée dans les archives de courriels.
---

# Maîtrise de la recherche avancée

## Objectif
Mener des recherches rigoureuses et reproductibles. Distinguer les faits vérifiés, les déductions raisonnables, les hypothèses et les inconnues. Préserver la provenance et réduire les faux positifs.

## Stratégie de recherche
1. Définir précisément la question de recherche et son périmètre.
2. Repérer les sources primaires faisant autorité avant d'élargir la recherche.
3. Construire des variantes de requêtes ciblées avec expressions exactes et synonymes.
4. Rechercher dans les langues et périodes pertinentes.
5. Recouper les affirmations importantes avec des sources indépendantes.
6. Consigner les URL, dates de consultation et de publication, auteurs et passages justificatifs.
7. Signaler les contradictions non résolues et les lacunes de preuve.

## Opérateurs de recherche utiles
- Expression exacte : `"account created"`
- Exclure un terme : `-newsletter`
- Limiter à un domaine : `site:example.com`
- Limiter à un type de fichier : `filetype:pdf`
- Limiter au titre : `intitle:registration`
- Limiter à l'URL : `inurl:verify`
- Alternatives : `(register OR signup OR "create account")`
- Bornes de dates, si prises en charge : `after:2020-01-01 before:2027-01-01`

La prise en charge des opérateurs varie selon le moteur de recherche. Vérifier les résultats au lieu de supposer que chaque opérateur fonctionne.

## Évaluation des sources
Évaluer :
- l'autorité de la source et sa proximité avec le fait sous-jacent;
- son caractère primaire ou secondaire;
- ses dates de publication/mise à jour et leur pertinence;
- la précision et le caractère direct des éléments fournis;
- l'indépendance des sources qui se corroborent;
- les conflits d'intérêts ou risques de manipulation.

Privilégier la documentation officielle, les documents originaux et les preuves directes. Ne pas considérer les extraits de résultats de recherche comme concluants.

## Recoupement et confiance
Utiliser plusieurs sources indépendantes pour les affirmations importantes. Qualifier la confiance d'élevée, moyenne ou faible et en expliquer la raison. Ne pas augmenter artificiellement la confiance parce que plusieurs pages répètent une même affirmation d'origine.

## OSINT légal et éthique
Utiliser uniquement des informations accessibles au public et des données obtenues de manière autorisée. Ne pas contourner les contrôles d'accès, exploiter des systèmes, usurper une identité ou recueillir des données personnelles inutiles. Respecter la vie privée et le droit applicable.

## Procédure d'audit Gmail / Google Takeout
1. Confirmer que les archives ont réellement été fournies. Ne jamais supposer qu'un ZIP existe.
2. Préserver les ZIP originaux et calculer leurs empreintes.
3. Examiner le contenu des archives et repérer les fichiers MBOX.
4. Analyser localement; traiter correctement MIME, encodages, messages multiparties et dates.
5. Extraire les domaines, expéditeurs, objets, dates et expressions candidates associés aux services.
6. Classer chaque élément candidat selon la taxonomie du projet :
   - CONFIRMED_ACCOUNT
   - PROBABLE_ACCOUNT
   - NEWSLETTER_ONLY
   - SERVICE_NOTIFICATION
   - REVIEW_REQUIRED
   - FALSE_POSITIVE
7. Dédupliquer les services normalisés tout en conservant les preuves par boîte.
8. Ne jamais déduire la date d'inscription du premier courriel observé.
9. Produire un rapport vérifiable avec provenance et incertitudes.
10. Examiner manuellement les cas ambigus ou importants.

### Indices de preuve courants
Potentiellement forts : confirmation explicite de création de compte, message de bienvenue confirmant l'inscription, activation achevée, adresse électronique déclarée vérifiée auprès d'un service nommé.

Faibles ou insuffisants à eux seuls : accueil à une lettre d'information, campagne promotionnelle, reçu de commande, avis d'expédition, notification générique, réinitialisation de mot de passe, consentement marketing. Le contexte compte; un message d'intégration propre à un service peut tout de même rester ambigu.

## Rapports
Distinguer les résultats des limites. Inclure les décomptes par classe et par boîte, la méthode, la période couverte, les erreurs de traitement et la file de vérification manuelle. Indiquer clairement que l'absence de courriel ne prouve pas l'absence d'un compte.
