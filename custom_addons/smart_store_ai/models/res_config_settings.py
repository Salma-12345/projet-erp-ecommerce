"""Lot 4 : page Paramètres du module (mêmes clés que celles lues par les lots 2 et 3)."""
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    smart_store_n8n_webhook_url = fields.Char(
        string='URL du webhook n8n', config_parameter='smart_store.n8n_webhook_url')
    smart_store_api_token = fields.Char(
        string='Jeton API partagé avec n8n', config_parameter='smart_store.api_token')
    smart_store_return_days = fields.Integer(
        string='Délai de retour (jours)', default=14,
        config_parameter='smart_store.return_days')
    smart_store_warranty_months = fields.Integer(
        string='Durée de garantie (mois)', default=12,
        config_parameter='smart_store.warranty_months')
    smart_store_stock_user_id = fields.Many2one(
        'res.users', string='Magasinier (activités de retour)',
        config_parameter='smart_store.stock_user_id')
