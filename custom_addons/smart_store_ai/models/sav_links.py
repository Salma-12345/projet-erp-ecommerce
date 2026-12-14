"""Lot 4 : boutons intelligents (nombre de tickets SAV) sur la commande et le client."""
from odoo import _, fields, models


def _tickets_action(name, domain, context):
    return {
        'type': 'ir.actions.act_window',
        'name': name,
        'res_model': 'smart.sav.ticket',
        'view_mode': 'list,kanban,form',
        'domain': domain,
        'context': context,
    }


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    sav_ticket_count = fields.Integer(string='Tickets SAV', compute='_compute_sav_ticket_count')

    def _compute_sav_ticket_count(self):
        data = self.env['smart.sav.ticket']._read_group(
            [('sale_order_id', 'in', self.ids)], ['sale_order_id'], ['__count'])
        counts = {order.id: count for order, count in data}
        for order in self:
            order.sav_ticket_count = counts.get(order.id, 0)

    def action_view_sav_tickets(self):
        self.ensure_one()
        return _tickets_action(
            _('Tickets SAV'), [('sale_order_id', '=', self.id)],
            {'default_sale_order_id': self.id, 'default_partner_id': self.partner_id.id})


class ResPartner(models.Model):
    _inherit = 'res.partner'

    sav_ticket_count = fields.Integer(string='Tickets SAV', compute='_compute_sav_ticket_count')

    def _compute_sav_ticket_count(self):
        data = self.env['smart.sav.ticket']._read_group(
            [('partner_id', 'child_of', self.ids)], ['partner_id'], ['__count'])
        counts = {partner.id: count for partner, count in data}
        for partner in self:
            children = self.env['res.partner'].search([('id', 'child_of', partner.id)])
            partner.sav_ticket_count = sum(counts.get(pid, 0) for pid in children.ids)

    def action_view_sav_tickets(self):
        self.ensure_one()
        return _tickets_action(
            _('Tickets SAV'), [('partner_id', 'child_of', self.id)],
            {'default_partner_id': self.id})
