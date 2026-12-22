# Lot 4 : Décision et pilotage (Mohamed Gharbi)

Branche : `lot4-decision-pilotage` (construite sur la fusion des lots 2 et 3).

## Contenu

### Partie Odoo (`custom_addons/smart_store_ai/`)
| Fichier | Rôle |
|---|---|
| `models/smart_sav_ticket_decision.py` | Champs de décision (`decision`, `decision_comment`, `decision_user_id`, `decision_date`, `final_reply`), boutons Analyser / Valider / Refuser / Démarrer / Résolu, filtre « délai dépassé », libellés en français |
| `wizard/sav_decision_wizard.py` | Assistant de décision : commentaire facultatif, affiche le brouillon de l'IA |
| `models/sav_links.py` | Boutons intelligents « Tickets SAV » sur la commande et la fiche client |
| `models/res_config_settings.py` | Page Paramètres : webhook n8n, jeton, délai de retour, garantie, magasinier |
| `controllers/decision.py` | Route `POST /smart/api/sav/<id>/final_reply` (jeton Bearer, pas de doublon) |
| `security/smart_sav_groups.xml` | Groupes « SAV / Utilisateur » et « SAV / Responsable » |
| `views/ticket_views_lot4.xml` | Liste, formulaire, kanban, recherche, pivot, graphique, catégories, menus |
| `views/sav_links_settings_views.xml` | Boutons intelligents et page Paramètres |
| `data/automation_lot4.xml` | Action automatisée : ticket « À valider » → événement `to_validate` envoyé à n8n |
| `data/mail_template_cloture.xml` | E-mail envoyé au client quand son ticket est marqué résolu |
| `data/demo_data.xml` | 4 clients, 3 produits, 4 commandes (5 j, 10 j, 3 mois, 14 mois), 6 tickets |

### Partie n8n (`workflows/`)
| Fichier | Rôle |
|---|---|
| `sav_lot4_decision.json` | Webhook protégé par jeton → aiguillage `decision` / `to_validate` ; branche 2 (lecture, Gemini, e-mail, enregistrement), notification du responsable |
| `sav_lot4_erreur.json` | Workflow d'erreur : retrouve le ticket, le passe en « Analyse échouée », prévient l'équipe |

## Installation
1. `docker compose up -d`
2. Mettre à jour le module : Applications → SmartTech Store - SAV intelligent → Mettre à jour
   (ou `docker compose exec odoo odoo -d db_projet -u smart_store_ai --stop-after-init`).
   Après l'ajout de fichiers Python, redémarrer le conteneur Odoo.
3. Dans n8n : importer les deux JSON, puis créer les identifiants
   - « Odoo db_projet » (Odoo API) ;
   - « Google Gemini(PaLM) Api account » (clé Google AI Studio) ;
   - « SmartTech jeton API (local) » (Header Auth : `Authorization` = `Bearer <jeton>`) ;
   - « n8n API (lecture exécutions) » (Header Auth : `X-N8N-API-KEY`, clé n8n avec le seul droit `execution:read`) ;
   - un compte SMTP (en démo : Mailpit, hôte `mailpit`, port 1025, sans authentification).
4. Publier le workflow commun et le workflow d'erreur, puis ouvrir le workflow commun >
   Settings > Error workflow et choisir « SAV - Lot 4 workflow d'erreur ». Ce réglage est à faire à la
   main sur chaque poste : il n'est pas transporté par l'export JSON. Sans lui, un ticket en panne ne
   passe pas en « Analyse échouée ».
5. Dans Odoo, SAV Intelligent → Configuration → Paramètres :
   URL du webhook commun `http://n8n:5678/webhook/sav` et le même jeton que dans n8n.

Les deux branches du lot 4 font partie du workflow commun `workflows/sav_workflow_principal.json`
(PR #2 ; installation complète : voir `docs/README_lot1.md`). `sav_lot4_decision.json` reste la version
autonome du lot 4 (webhook `sav-decision`) : ne pas publier les deux en même temps pour la démo.

Les appels HTTP vers Odoo envoient l'en-tête `X-Odoo-Database` (`db_projet` dans les fichiers du lot 4) :
mettre le nom de sa propre base, par exemple `smartstore`.

## Points d'intégration avec les autres lots
- **Lot 1 (Salma)** : le webhook commun `sav` et son aiguillage envoient l'événement `decision` vers
  « Lire le ticket » et l'événement `to_validate` vers « Lire le ticket à valider ».
- **Lot 3 (Mouadh)** : sa route `/result` met le ticket en `to_validate` ; l'action automatisée du lot 4
  déclenche alors la notification. Le workflow d'erreur réutilise cette route avec `force: true`.
- Les noms d'états sont ceux du lot 2 : `analyzing`, `resolved`, `analysis_failed`.

## Choix techniques
- Le délai cible du ticket suit sa catégorie, y compris quand c'est l'analyse IA qui la choisit.
- « Relancer l'analyse » efface la date d'analyse : la route du lot 3 accepte alors le nouveau résultat.
- Si Gemini est indisponible (3 essais), le client reçoit un e-mail de secours fondé sur la décision et le
  commentaire du responsable, jamais sur le brouillon de l'IA (écrit avant la décision).
- Les vues du lot 2 sont **héritées** (pas réécrites) pour garder le travail de Sarra intact.
- Gemini `gemini-3.5-flash-lite` (le modèle 2.5 Flash du cahier n'est plus proposé aux nouveaux comptes).
- Aucun secret dans le dépôt : jetons et clés sont dans les identifiants n8n et les paramètres Odoo.
