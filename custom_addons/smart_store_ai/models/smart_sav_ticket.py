import logging
from datetime import timedelta

import requests
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class SmartSavTicket(models.Model):
    _name = 'smart.sav.ticket'
    _description = 'SAV Ticket'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'

    _name_uniq = models.Constraint(
        'unique(name)',
        'The ticket reference must be unique.',
    )

    name = fields.Char(
        string='Reference', required=True, copy=False,
        readonly=True, default='New',
    )
    state = fields.Selection(
        [
            ('new', 'New'),
            ('analyzing', 'Analysing'),
            ('to_validate', 'To validate'),
            ('accepted', 'Accepted'),
            ('refused', 'Refused'),
            ('in_progress', 'In progress'),
            ('resolved', 'Resolved'),
            ('analysis_failed', 'Analysis failed'),
        ],
        string='Status', default='new', required=True,
        tracking=True, copy=False,
    )
    partner_id = fields.Many2one(
        'res.partner', string='Customer', required=True, tracking=True,
    )
    email = fields.Char(
        string='Customer email',
        compute='_compute_email', store=True, readonly=False,
    )
    sale_order_id = fields.Many2one(
        'sale.order', string='Order', tracking=True,
        domain="[('partner_id', '=', partner_id)]",
    )
    product_id = fields.Many2one(
        'product.product', string='Product', tracking=True,
    )
    ticket_type = fields.Selection(
        [
            ('return', 'Return'),
            ('exchange', 'Exchange'),
            ('repair', 'Repair'),
            ('claim', 'Claim'),
        ],
        string='Type', required=True, default='return', tracking=True,
    )
    description = fields.Text(string='Description')
    user_id = fields.Many2one(
        'res.users', string='Responsible', tracking=True,
    )

    # Business rules (computed)
    order_date = fields.Datetime(
        string='Order date', related='sale_order_id.date_order',
    )
    days_since_order = fields.Integer(
        string='Days since order', compute='_compute_eligibility',
    )
    return_eligible = fields.Boolean(
        string='Eligible for return', compute='_compute_eligibility',
    )
    under_warranty = fields.Boolean(
        string='Under warranty', compute='_compute_eligibility',
    )
    target_hours = fields.Float(
        string='Target time (hours)', default=48.0,
    )
    deadline_exceeded = fields.Boolean(
        string='Deadline exceeded', compute='_compute_deadline_exceeded',
    )

    @api.depends('partner_id')
    def _compute_email(self):
        for ticket in self:
            ticket.email = ticket.partner_id.email

    @api.model
    def _get_int_param(self, key, default):
        value = self.env['ir.config_parameter'].sudo().get_param(key)
        try:
            return int(value) if value else default
        except ValueError:
            return default

    @api.depends('sale_order_id.date_order')
    def _compute_eligibility(self):
        return_days = self._get_int_param('smart_store.return_days', 14)
        warranty_months = self._get_int_param(
            'smart_store.warranty_months', 12)
        now = fields.Datetime.now()
        for ticket in self:
            order_date = ticket.sale_order_id.date_order
            if order_date:
                days = (now - order_date).days
                ticket.days_since_order = days
                ticket.return_eligible = days <= return_days
                ticket.under_warranty = now <= (
                    order_date + relativedelta(months=warranty_months))
            else:
                ticket.days_since_order = 0
                ticket.return_eligible = False
                ticket.under_warranty = False

    @api.depends('create_date', 'target_hours', 'state')
    def _compute_deadline_exceeded(self):
        now = fields.Datetime.now()
        for ticket in self:
            if ticket.state in ('refused', 'resolved') or not ticket.create_date:
                ticket.deadline_exceeded = False
            else:
                limit = ticket.create_date + timedelta(
                    hours=ticket.target_hours)
                ticket.deadline_exceeded = now > limit

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = (
                    self.env['ir.sequence'].next_by_code('smart.sav.ticket')
                    or 'New'
                )
        return super().create(vals_list)

    def _send_to_n8n(self, event):
        """Send an event (new_ticket, analysis_requested, decision)
        to the n8n webhook. Never blocks the ticket creation."""
        params = self.env['ir.config_parameter'].sudo()
        url = params.get_param('smart_store.n8n_webhook_url')
        token = params.get_param('smart_store.api_token')
        for ticket in self:
            if not url:
                ticket.message_post(
                    body="n8n webhook URL is not configured.")
                continue
            headers = {'Content-Type': 'application/json'}
            if token:
                headers['Authorization'] = 'Bearer %s' % token
            payload = {
                'event': event,
                'ticket_id': ticket.id,
                'name': ticket.name,
            }
            try:
                response = requests.post(
                    url, json=payload, headers=headers, timeout=5)
                response.raise_for_status()
            except Exception as exc:
                _logger.warning("n8n call failed for %s: %s",
                                ticket.name, exc)
                ticket.message_post(
                    body="n8n call failed (%s): %s" % (event, exc))