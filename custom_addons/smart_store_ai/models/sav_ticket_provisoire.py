"""PROVISOIRE : remplacé par le modèle smart.sav.ticket de Sarra (lot 2)."""
from odoo import fields, models


class SavTicketProvisoire(models.Model):
    _name = "smart.sav.ticket"
    _description = "Ticket SAV"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char("Référence", required=True, default="SAV/TEST")
    partner_id = fields.Many2one("res.partner", "Client")
    description = fields.Text("Description")
    state = fields.Selection([
        ("new", "Nouveau"), ("analysis", "En analyse"),
        ("to_validate", "À valider"), ("accepted", "Accepté"),
        ("refused", "Refusé"), ("in_progress", "En cours"),
        ("done", "Résolu"), ("failed", "Analyse échouée"),
    ], string="État", default="new", tracking=True)
