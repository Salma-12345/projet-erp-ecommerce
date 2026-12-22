# Plan de tests (recette) : SmartTech Store

Rédigé par Mohamed Gharbi (lot 4). Chaque lot a d'abord été testé sur sa branche, puis les tests
qui font intervenir plusieurs lots ont été refaits avec le workflow commun
(`workflows/sav_workflow_principal.json`) : une première fois par Salma, puis rejoués le 22/12/2026 sur
le poste de Mohamed avec les quatre lots réunis.

## 1. Tests d'acceptation du cahier des charges (section 14.2)

| N° | Scénario | Résultat attendu | Résultat obtenu | Statut |
|---|---|---|---|---|
| 1 | Lancer le projet sur un PC neuf avec le README | Odoo, PostgreSQL et n8n démarrent | `docker compose up -d` : services démarrés, module installé sans erreur sur deux postes (Salma et Mohamed). Pas encore essayé sur un PC neuf avec un README général | ⚠️ partiel |
| 2 | Déposer une demande sur /sav avec une photo | Référence SAV et ticket visible dans /my/sav | Demandes `SAV/2026/0008` (Salma) et `SAV/2026/0011` (Mohamed) créées avec leur photo, référence affichée, ticket visible dans /my/sav. L'accusé de réception passe par la file d'attente d'Odoo : il peut partir jusqu'à 1 h plus tard | ✅ |
| 3 | Créer un nouveau ticket | Analyse en moins de 60 s, message dans le chatter | `SAV/2026/0012` : 7 s (Salma) ; `SAV/2026/0009` : 5 s sans photo, `SAV/2026/0011` : 21 s avec photo (Mohamed). Note « Analyse IA » dans le chatter, e-mail envoyé au client | ✅ |
| 4 | Demande pour un produit hors garantie | Refus automatique et e-mail avec le motif | `SAV/2026/0010`, commande de 14 mois : refusée en 4 s, e-mail « La garantie de 12 mois est expirée (commande passée il y a 433 jours) » | ✅ |
| 5 | Demande urgente (client très mécontent) | Ticket « À valider » et responsable notifié | `SAV/2026/0011` : priorité urgente, état « À valider », e-mail « [SAV URGENT] » reçu par le responsable | ✅ |
| 6 | Valider un ticket en tant que responsable | Réponse finale au client, état mis à jour | Valider + commentaire → état « Accepté », réponse rédigée par Gemini, e-mail reçu par le client, réponse enregistrée dans le chatter | ✅ |
| 7 | Relancer l'analyse d'un ticket déjà traité | Aucun doublon | Ticket déjà décidé : la relance est bloquée. Décision envoyée deux fois : 1 seul e-mail, et la route `/final_reply` répond `already_sent`. Ticket « À valider » : la relance refait l'analyse sur le même ticket | ✅ |
| 8 | Portail avec un autre compte client | Le client ne voit que ses tickets | Amine ne voit que ses tickets ; en ouvrant un ticket d'Ines, il est renvoyé vers sa liste | ✅ |
| 9 | Inspecter le dépôt GitHub | Aucun secret | Exports n8n contrôlés automatiquement : aucun jeton, aucune clé ; secrets locaux exclus de Git | ✅ |

## 2. Tests unitaires du lot 4

| Fonction | Test | Résultat |
|---|---|---|
| Vues | Liste, formulaire, kanban, pivot, graphique, recherche se chargent | ✅ |
| Boutons | « Valider » et « Refuser » visibles seulement à l'état « À valider » et pour le groupe Responsable | ✅ |
| Décision | L'assistant enregistre décision, commentaire, auteur, date et met l'état à jour | ✅ |
| Décision | Refuser un ticket qui n'est pas « À valider » est bloqué | ✅ |
| Traitement | « Démarrer le traitement » puis « Marquer résolu » | ✅ |
| Filtres | Urgents, Délai dépassé (champ calculé rendu filtrable), Mes tickets | ✅ |
| Boutons intelligents | Commande S00006 : « Tickets SAV 2 » ; fiche client : nombre exact | ✅ |
| Paramètres | La page modifie `smart_store.return_days`, `api_token`, `n8n_webhook_url` | ✅ |
| Sécurité | Webhook n8n : 403 sans jeton ou avec un mauvais jeton, 200 avec le bon | ✅ |
| Sécurité | Route `/final_reply` : 401 sans jeton | ✅ |
| Données de démo | Règles métier : 5 j → retour possible ; 3 mois → garantie seule ; 14 mois → hors garantie | ✅ |
| Workflow d'erreur | Panne simulée (client sans e-mail) dans le workflow commun, workflow d'erreur sélectionné → ticket « Analyse échouée » en 10 s avec motif + e-mail à l'équipe | ✅ |
| Gemini indisponible | Panne simulée (modèle inexistant), décision acceptée puis refusée → e-mail de secours conforme à la décision, réponse enregistrée dans Odoo | ✅ |
| Clôture | « Marquer résolu » sur `SAV/2026/0014` → état « Résolu » et e-mail « Votre demande SAV/2026/0014 est résolue » reçu par le client | ✅ |
| Délai par catégorie | Demande classée « Livraison » par l'analyse IA → délai cible de 24 h sur le ticket (48 h avant correction) | ✅ |
| Installation | Installation de la branche dans une base neuve : aucune erreur, données de démo créées | ✅ |
| Relance d'analyse | « Relancer l'analyse » sur un ticket « À valider » → nouvelle analyse en 18 s, puis retour à « À valider » | ✅ |

## 3. Défauts trouvés pendant l'intégration et corrigés
| Défaut | Correction |
|---|---|
| « Relancer l'analyse » laissait le ticket bloqué en « En analyse » | La date d'analyse est effacée avant la relance |
| Gemini indisponible : réponse enregistrée comme envoyée, mais aucun e-mail au client | E-mail de secours ajouté |
| Corps JSON des nœuds Gemini du lot 3 coupé par n8n (`}}`) | Espaces ajoutés entre les accolades (remarque de Salma) |
| Aucun e-mail de clôture, délai cible toujours à 48 h | Modèle d'e-mail ajouté, délai repris de la catégorie |

## 4. Limites connues
- Les délais de la page Paramètres (14 jours, 12 mois) changent l'affichage dans Odoo, mais le nœud
  « Rules check » de n8n utilise encore des valeurs fixes.
- Le workflow d'erreur doit être sélectionné à la main dans les réglages du workflow commun.

## 5. Captures
Voir `docs/captures_lot4/` (kanban, formulaire, assistant, pivot, paramètres, bouton intelligent,
boîte mail de test, workflows n8n).
