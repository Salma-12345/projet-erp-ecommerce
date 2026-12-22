# État du lot 4 et liens avec les autres lots

**Lot 4 : Décision et pilotage — Mohamed Gharbi**
Branche : `lot4-decision-pilotage` · État au 22/12/2026

---

## 1. Ce qui est terminé

| Élément demandé (cahier, section 12) | État | Où |
|---|---|---|
| Vues back-office : liste, formulaire, kanban, pivot / graphique | ✅ Fait et testé | `views/ticket_views_lot4.xml` |
| Boutons Analyser, Valider, Refuser (+ Démarrer, Marquer résolu) | ✅ Fait et testé | `models/smart_sav_ticket_decision.py`, `wizard/` |
| Boutons intelligents (commande, fiche client) | ✅ Fait et testé | `models/sav_links.py` |
| Paramètres du module | ✅ Fait et testé | `models/res_config_settings.py` |
| n8n : branche « À valider » + notification du responsable | ✅ Fait et testé | `workflows/sav_lot4_decision.json`, `data/automation_lot4.xml` |
| n8n : branche 2 (décision → Gemini → e-mail final) | ✅ Fait et testé | `workflows/sav_lot4_decision.json`, `controllers/decision.py` |
| n8n : workflow d'erreur (« Analyse échouée ») | ✅ Fait et testé | `workflows/sav_lot4_erreur.json` |
| E-mail de clôture au client | ✅ Fait et testé | `data/mail_template_cloture.xml` |
| Données de démonstration (clients, commandes, catégories) | ✅ Fait | `data/demo_data.xml` (catégories : lot 3) |
| Plan de tests (recette) | ✅ Rédigé et exécuté | `docs/plan_de_tests_lot4.md` |
| Documentation du lot | ✅ Fait | `docs/README_lot4.md`, `docs/captures_lot4/` |

En plus, la branche contient **la fusion des lots 2 et 3**, qui ne s'installaient pas ensemble :
modèle provisoire du lot 3 supprimé, manifeste, droits et `__init__.py` fusionnés.
→ **Inutile de refaire cette fusion** : partir de cette branche.

---

## 2. Intégration avec les autres lots

| Élément | État |
|---|---|
| Branches `decision` et `to_validate` raccordées à l'aiguillage commun | ✅ Fait |
| URL du webhook commun dans les Paramètres | ✅ Fait |
| Tests de recette 2, 3, 4 et 8 avec les quatre lots réunis | ✅ Faits (`docs/plan_de_tests_lot4.md`) |
| Workflow d'erreur testé avec le workflow commun | ✅ Fait ; à sélectionner dans les réglages n8n de chaque poste (`docs/README_lot4.md`) |
| E-mail de secours si Gemini est indisponible | ✅ Fait dans `sav_lot4_decision.json` ; à reporter dans le workflow commun (PR #2) |
| Relecture croisée des Pull Requests | PR #1 approuvée par Salma |

---

## 3. Liens entre mon lot et les autres

```
                 ┌──────────────── Lot 1 (Salma) ─────────────────┐
 Client ──/sav──>│ formulaire, portail /my/sav, webhook + Switch  │
                 └───────────────┬────────────────────────────────┘
                                 │ événements : new_ticket, analysis_requested,
                                 │              to_validate, decision
          ┌──────────────────────┼──────────────────────────────┐
          ▼                      ▼                              ▼
   Lot 2 (Sarra)          Lot 3 (Mouadh)                 Lot 4 (Mohamed)
   ticket, états,         catégories, champs IA,         écrans du responsable,
   règles 14 j / 12 mois, route /result, Gemini,         décision, notification,
   branche « non          branche « accepté »            réponse finale, erreurs
   éligible »
```

### Ce que j'utilise des autres lots
| Lot | Ce que mon lot utilise | Pourquoi |
|---|---|---|
| **Lot 2 (Sarra)** | Modèle `smart.sav.ticket`, états, `_send_to_n8n()`, vues de base | Mes vues **héritent** des siennes ; mes boutons appellent sa méthode d'envoi vers n8n |
| **Lot 3 (Mouadh)** | Champs `priority`, `sentiment`, `ai_summary`, `ai_draft_reply`, `category_id`, route `/smart/api/sav/<id>/result` | Kanban et filtres par priorité ; le brouillon de l'IA sert de base à la réponse finale ; le workflow d'erreur écrit « Analyse échouée » par sa route (`force: true`) |
| **Lot 1 (Salma)** | Webhook commun + aiguillage | Point d'entrée unique de n8n : mes deux branches y sont raccordées |

### Ce que les autres lots utilisent du mien
| Lot | Ce qu'il utilise de mon lot |
|---|---|
| **Lot 1** | Les paramètres (URL du webhook, jeton) ; le menu SAV Intelligent ; les groupes d'accès pour la règle portail |
| **Lot 2** | La page Paramètres règle les délais affichés dans Odoo (`smart_store.return_days`, `warranty_months`) ; les règles n8n utilisent encore 14 jours et 12 mois en valeurs fixes ; le bouton « Analyser » relance le traitement |
| **Lot 3** | Le passage à « À valider » écrit par sa route déclenche ma notification ; le paramètre « Magasinier » choisit qui reçoit son activité de retour |
| **Tous** | Les données de démo et le plan de tests servent à la démonstration et à la recette finale |

### Accords à respecter (noms communs)
- **Événements envoyés à n8n** : `new_ticket`, `analysis_requested`, `to_validate`, `decision`.
- **États (lot 2)** : `new`, `analyzing`, `to_validate`, `accepted`, `refused`, `in_progress`, `resolved`, `analysis_failed`.
- **Paramètres système** : `smart_store.n8n_webhook_url`, `smart_store.api_token`,
  `smart_store.return_days`, `smart_store.warranty_months`, `smart_store.stock_user_id`.
- **Modèle Gemini** : `gemini-3.5-flash-lite` (le 2.5 Flash du cahier n'est plus disponible).
- **Secrets** : jamais dans Git ; dans les identifiants n8n et les paramètres Odoo.

---

## 4. Intégration
Les quatre lots sont réunis dans `workflows/sav_workflow_principal.json` (lot 1, PR #2) :
- sortie `decision` de l'aiguillage → nœud « Lire le ticket » ;
- sortie `to_validate` → nœud « Lire le ticket à valider ».

Recette complète : `docs/plan_de_tests_lot4.md`.
