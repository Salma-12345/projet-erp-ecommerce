# Plan de tests (recette) : SmartTech Store

Rédigé par Mohamed Gharbi (lot 4). Tests exécutés le 15/12/2026 sur la branche
`lot4-decision-pilotage` (lots 2, 3 et 4 fusionnés). Le lot 1 n'étant pas encore livré,
les tests qui en dépendent sont marqués « en attente ».

## 1. Tests d'acceptation du cahier des charges (section 14.2)

| N° | Scénario | Résultat attendu | Résultat obtenu | Statut |
|---|---|---|---|---|
| 1 | Lancer le projet sur un PC neuf avec le README | Odoo, PostgreSQL et n8n démarrent | `docker compose up -d` : 3 conteneurs démarrés ; module installé sur une base neuve (désinstallation puis réinstallation) sans erreur | ✅ |
| 2 | Déposer une demande sur /sav avec une photo | Référence SAV et ticket visible dans /my/sav | Formulaire et portail du lot 1 non livrés | ⏳ lot 1 |
| 3 | Créer un nouveau ticket | Analyse en moins de 60 s, message dans le chatter | Ticket `SAV/2026/0001` créé, événement envoyé à n8n et tracé dans le chatter ; l'analyse IA (lot 3) est encore déclenchée manuellement | ⚠️ partiel |
| 4 | Demande pour un produit hors garantie | Refus automatique et e-mail avec le motif | Commande de 14 mois : `under_warranty` = faux, `return_eligible` = faux (règles du lot 2) ; branche de refus livrée par le lot 2 | ✅ règles / ⏳ intégration |
| 5 | Demande urgente (client très mécontent) | Ticket « À valider » et responsable notifié | Ticket passé à « À valider » → e-mail « [SAV à valider] SAV/2026/0001 » reçu en quelques secondes | ✅ |
| 6 | Valider un ticket en tant que responsable | Réponse finale au client, état mis à jour | Valider + commentaire → état « Accepté », réponse rédigée par Gemini, e-mail reçu par le client, réponse enregistrée dans le chatter | ✅ |
| 7 | Relancer l'analyse d'un ticket déjà traité | Aucun doublon | Décision renvoyée deux fois : 1 seul e-mail (nœud « Déjà répondu ? ») ; la route `/final_reply` répond `already_sent` | ✅ |
| 8 | Portail avec un autre compte client | Le client ne voit que ses tickets | Règle portail du lot 1 non livrée | ⏳ lot 1 |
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
| Workflow d'erreur | Panne simulée (client sans e-mail) → ticket « Analyse échouée » avec motif + e-mail à l'équipe | ✅ |
| Gemini indisponible | Sortie d'erreur du nœud Gemini → réponse par défaut enregistrée | ✅ (chemin prévu, non déclenché en test) |

## 3. Captures
Voir `docs/captures_lot4/` (kanban, formulaire, assistant, pivot, paramètres, bouton intelligent,
boîte mail de test, workflows n8n).
