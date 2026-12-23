# Lot 2 : Ticket et règles métier (Sarra Draouil)

## Contenu
- `custom_addons/smart_store_ai/models/smart_sav_ticket.py` : modèle `smart.sav.ticket`, états, champs calculés, envoi vers n8n
- `custom_addons/smart_store_ai/data/sequence.xml` : séquence SAV/2026/xxxx
- `custom_addons/smart_store_ai/data/automation.xml` : action automatisée à la création
- `workflows/sav_lot2_regles.json` : export n8n (règles métier et branche « non éligible »)
- `docs/bpmn-sav-lot2.drawio` et `.png` : diagramme BPMN

## Paramètres système à créer dans Odoo (Paramètres, Technique)
| Clé | Valeur |
|---|---|
| `smart_store.n8n_webhook_url` | URL du webhook n8n |
| `smart_store.api_token` | Jeton partagé avec n8n |
| `smart_store.return_days` | 14 (optionnel) |
| `smart_store.warranty_months` | 12 (optionnel) |

## Lancer le lot
1. `docker compose up -d`
2. Mettre à jour le module : `docker compose exec odoo odoo -d <base> -u smart_store_ai --stop-after-init`
3. Importer `workflows/sav_lot2_regles.json` dans n8n et créer les identifiants Odoo et SMTP.