from odoo import fields, models


class SavTicketAI(models.Model):
    _inherit = "smart.sav.ticket"

    category_id = fields.Many2one("smart.sav.category", "Catégorie")
    priority = fields.Selection([
        ("low", "Basse"), ("normal", "Normale"),
        ("high", "Haute"), ("urgent", "Urgente"),
    ], string="Priorité")
    sentiment = fields.Selection([
        ("positive", "Positif"), ("neutral", "Neutre"),
        ("negative", "Négatif"), ("very_negative", "Très négatif"),
    ], string="Sentiment")
    ai_summary = fields.Text("Résumé IA")
    ai_photo_finding = fields.Text("Constat sur la photo")
    ai_draft_reply = fields.Text("Brouillon de réponse")
    ai_decision_reason = fields.Text("Motif de décision")
    ai_analysis_date = fields.Datetime("Date d'analyse", readonly=True, copy=False)
