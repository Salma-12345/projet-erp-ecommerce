# Architecture technique

## Vue d'ensemble
SmartTech Store repose sur trois services Docker Compose : Odoo 19 (boutique et SAV), PostgreSQL 16 (données) et n8n (orchestration). Gemini et l'envoi d'e-mails sont des services externes.

```mermaid
flowchart LR
  C[Client] --> O[Odoo 19]
  O --> P[(PostgreSQL 16)]
  O -- webhook --> N[n8n]
  N -- XML-RPC lecture --> O
  N -- POST résultat --> O
  N --> G[API Gemini]
  N --> M[E-mail / Telegram]
```

## Analyse IA (lot 3)
Si une photo est jointe, un premier appel Gemini décrit le dommage. Un second appel renvoie en JSON la catégorie, la priorité, le sentiment, un résumé et un brouillon de réponse. n8n envoie le résultat à `POST /smart/api/sav/<id>/result`.

Le cahier des charges prévoyait Gemini 2.5 Flash. Ce modèle ayant été retiré, le workflow utilise gemini-3.5-flash-lite.

## Sécurité et fiabilité
- La route exige un jeton Bearer, lu dans le paramètre système `smart_store.api_token` (erreur 401 sinon).
- Les clés sont enregistrées dans les identifiants n8n, pas dans le fichier du workflow.
- Un ticket déjà analysé n'est pas modifié une seconde fois.
- Les appels Gemini sont relancés jusqu'à trois fois en cas d'échec.

## Activité magasinier
Quand un ticket est accepté, Odoo crée une activité « Préparer le retour du produit ».
