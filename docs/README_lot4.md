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
4. Publier les deux workflows (le workflow d'erreur doit aussi être publié).
5. Dans Odoo, SAV Intelligent → Configuration → Paramètres :
   URL du webhook `http://n8n:5678/webhook/sav-decision` et le même jeton que dans n8n.

## Points d'intégration avec les autres lots
- **Lot 1 (Salma)** : quand le Switch commun existe, brancher sa sortie `decision` sur le nœud
  « Lire le ticket » et sa sortie `to_validate` sur « Lire le ticket à valider » ; le webhook commun
  remplace alors `sav-decision`.
- **Lot 3 (Mouadh)** : sa route `/result` met le ticket en `to_validate` ; l'action automatisée du lot 4
  déclenche alors la notification. Le workflow d'erreur réutilise cette route avec `force: true`.
- Les noms d'états sont ceux du lot 2 : `analyzing`, `resolved`, `analysis_failed`.

## Choix techniques
- Les vues du lot 2 sont **héritées** (pas réécrites) pour garder le travail de Sarra intact.
- Gemini `gemini-3.5-flash-lite` (le modèle 2.5 Flash du cahier n'est plus proposé aux nouveaux comptes).
- Aucun secret dans le dépôt : jetons et clés sont dans les identifiants n8n et les paramètres Odoo.
