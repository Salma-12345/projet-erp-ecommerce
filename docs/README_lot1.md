# Lot 1 : Dépôt et suivi des demandes (Salma El Abed)

Branche : `lot1-depot-suivi`.

## Contenu

### Partie Odoo (`custom_addons/smart_store_ai/`)
- `controllers/portal_sav.py` : formulaire `/sav`, envoi `/sav/envoyer`, espace client `/my/sav` et `/my/sav/<id>`
- `views/portal_sav_templates.xml` : formulaire, page de confirmation, liste et détail dans l'espace client, carte « Mes demandes SAV » sur `/my`
- `security/sav_portal_rules.xml` : règle d'enregistrement, un client ne voit que ses propres tickets
- `security/ir.model.access.csv` : droits en lecture pour le groupe Portail (tickets et catégories)
- `data/mail_template_sav.xml` : e-mail d'accusé de réception
- `__manifest__.py` : dépendance `portal` et nouveaux fichiers

### Partie n8n (`workflows/`)
- `sav_workflow_principal.json` : le workflow commun de l'équipe. Mes nœuds sont « Webhook commun SAV », « Attendre Odoo (3 s) », « Aiguillage par événement », « Lire la photo du ticket », « Lire les catégories » et « Donnees du ticket ». Les autres nœuds viennent des lots 2, 3 et 4.

### Docker
- Service `mailpit` ajouté dans `docker-compose.yml` : boîte mail de test, visible sur http://localhost:8025.

## Fonctionnement
1. Le client connecté remplit le formulaire `/sav` : il choisit un produit parmi ses commandes confirmées, le type de demande, décrit le problème et peut joindre des photos.
2. Odoo crée le ticket, rattache les photos et envoie l'accusé de réception.
3. L'action automatisée du lot 2 envoie l'événement `new_ticket` au webhook n8n, avec le jeton.
4. n8n vérifie le jeton, attend 3 secondes (le temps qu'Odoo enregistre le ticket), puis aiguille selon l'événement :
   - `new_ticket` et `analysis_requested` : règles du lot 2, puis lecture de la photo et des catégories, puis analyse IA du lot 3 ;
   - `to_validate` : notification du responsable (lot 4) ;
   - `decision` : réponse finale au client (lot 4).
5. Le client suit l'avancement dans « Mes demandes SAV » (`/my/sav`).

## Sécurité
- Les routes `/sav` et `/my/sav` demandent d'être connecté (`auth='user'`).
- Le formulaire vérifie que le produit choisi fait bien partie d'une commande du client.
- Dans l'espace client, la liste est lue sans `sudo()` : c'est la règle d'enregistrement qui filtre. Le détail passe par `_document_check_access`, sinon le client est renvoyé vers `/my/sav`.
- Seules les images sont acceptées en pièce jointe.
- Le webhook n8n refuse tout appel sans l'en-tête `Authorization: Bearer <jeton>` (réponse 403).

## Installation
1. `docker compose up -d`
2. Mettre à jour le module :
   `docker compose exec odoo odoo -d smartstore -u smart_store_ai --stop-after-init --no-http`
   puis `docker compose restart odoo`.
3. Odoo, SAV Intelligent > Configuration > Paramètres : URL du webhook `http://n8n:5678/webhook/sav` et le jeton.
4. Pour voir les e-mails d'Odoo dans Mailpit : Paramètres > Technique > Serveurs de messagerie sortants, serveur `mailpit`, port 1025, sans chiffrement. L'utilisateur admin doit avoir une adresse e-mail, sinon le test de connexion échoue.
5. Dans n8n, créer les identifiants. Les noms doivent être exactement ceux-ci, car le workflow les retrouve par leur nom :
   - « Odoo SmartTech » (Odoo API : `http://odoo:8069`, base `smartstore`) ;
   - « SmartTech jeton API » (Header Auth : `Authorization` = `Bearer <jeton>`) ;
   - « Gemini (clé API) » (Header Auth : `x-goog-api-key` = clé Google AI Studio) ;
   - « Google Gemini » (Google Gemini(PaLM) Api, même clé) ;
   - « Mailpit (test local) » (SMTP : hôte `mailpit`, port 1025, SSL désactivé, sans utilisateur).
6. Importer `workflows/sav_workflow_principal.json`, vérifier l'identifiant de chaque nœud, puis publier le workflow.

## Tests réalisés
| Test | Résultat |
|---|---|
| Admin sans commande confirmée ouvre `/sav` | Message « Vous n'avez pas encore de commande confirmée » |
| Amine ouvre `/my/sav/2` (ticket d'un autre client) | Renvoyé vers sa propre liste |
| Demande envoyée depuis `/sav` | Ticket créé, photo jointe, accusé de réception dans Mailpit |
| Mauvais identifiant sur le webhook | Erreur 403, message dans l'historique du ticket |
| Échange, clavier QWERTY au lieu d'AZERTY | Accepté automatiquement, e-mail d'instructions au client |
| Échange, client très mécontent (écran fissuré) | À valider, priorité urgente, e-mail [SAV URGENT] au responsable |
| Réparation, batterie | Accepté automatiquement |

## Points d'intégration avec les autres lots
- « Get ticket » (lot 2) lit aussi le champ `description`, utilisé par l'analyse IA.
- Les appels HTTP vers Odoo envoient l'en-tête `X-Odoo-Database: smartstore`, car il y a plusieurs bases sur le même Odoo. À changer si la base porte un autre nom.
- « Gemini image » et « Gemini classement » (lot 3) : espaces ajoutés entre les accolades du corps JSON. Sinon n8n coupe l'expression au premier `}}` et affiche « invalid syntax ».
- Les webhooks `sav-ticket` (lot 2) et `sav-decision` (lot 4) sont remplacés par le webhook commun `sav`.

## Limites connues
- Seule la première photo du ticket est envoyée à Gemini.
- Avec `analysis_requested`, un ticket déjà « À valider » n'est pas réanalysé : la règle du lot 2 s'arrête sur les tickets déjà traités.
- Le workflow d'erreur du lot 4 n'est pas encore relié au workflow commun.
