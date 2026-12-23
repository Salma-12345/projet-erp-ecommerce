from odoo import fields, models


class SavCategory(models.Model):
    _name = "smart.sav.category"
    _description = "Catégorie de problème SAV"
    _order = "name"

    name = fields.Char("Nom", required=True)
    description = fields.Text("Description")
    target_delay = fields.Integer("Délai cible (heures)", default=48)
    active = fields.Boolean("Actif", default=True)

    _name_uniq = models.Constraint(
        "unique(name)",
        "Cette catégorie existe déjà.",
    )
