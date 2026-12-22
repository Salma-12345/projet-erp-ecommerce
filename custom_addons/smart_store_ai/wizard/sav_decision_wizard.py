"""Lot 4 : assistant de décision (commentaire facultatif avant Valider / Refuser)."""
from odoo import fields, models


class SavDecisionWizard(models.TransientModel):
    _name = 'smart.sav.decision.wizard'
    _description = 'Décision du responsable SAV'

    ticket_id = fields.Many2one('smart.sav.ticket', string='Ticket', required=True, readonly=True)
    decision = fields.Selection(
        [('accepted', 'Accepter'), ('refused', 'Refuser')],
        string='Décision', required=True, readonly=True)
    comment = fields.Text(
        string='Commentaire',
        help="Facultatif. Gemini s'en servira pour rédiger la réponse finale au client.")
    ai_draft_reply = fields.Text(related='ticket_id.ai_draft_reply', string="Brouillon de l'IA")

    def action_confirm(self):
        self.ensure_one()
        self.ticket_id._apply_decision(self.decision, self.comment)
        return {'type': 'ir.actions.act_window_close'}
