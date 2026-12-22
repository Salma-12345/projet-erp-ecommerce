"""Lot 4 (Mohamed Gharbi) : décision du responsable et pilotage du SAV."""
from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class SmartSavTicketDecision(models.Model):
    _inherit = 'smart.sav.ticket'

    # Libellés en français (exigence « interface en français » du cahier des charges).
    # Les valeurs techniques restent celles du lot 2.
    name = fields.Char(string='Référence')
    state = fields.Selection(
        selection=[
            ('new', 'Nouveau'),
            ('analyzing', 'En analyse'),
            ('to_validate', 'À valider'),
            ('accepted', 'Accepté'),
            ('refused', 'Refusé'),
            ('in_progress', 'En cours'),
            ('resolved', 'Résolu'),
            ('analysis_failed', 'Analyse échouée'),
        ],
        string='État', group_expand=True,
    )
    ticket_type = fields.Selection(
        selection=[
            ('return', 'Retour'),
            ('exchange', 'Échange'),
            ('repair', 'Réparation'),
            ('claim', 'Réclamation'),
        ],
        string='Type',
    )
    partner_id = fields.Many2one(string='Client')
    email = fields.Char(string='E-mail du client')
    sale_order_id = fields.Many2one(string='Commande')
    product_id = fields.Many2one(string='Produit')
    user_id = fields.Many2one(string='Responsable')
    order_date = fields.Datetime(string='Date de commande')
    days_since_order = fields.Integer(string='Jours depuis la commande')
    return_eligible = fields.Boolean(string='Éligible au retour')
    under_warranty = fields.Boolean(string='Sous garantie')
    target_hours = fields.Float(string='Délai cible (heures)')
    deadline_exceeded = fields.Boolean(
        string='Délai dépassé', search='_search_deadline_exceeded')

    # Décision du responsable SAV
    decision = fields.Selection(
        [('accepted', 'Accepté'), ('refused', 'Refusé')],
        string='Décision', readonly=True, copy=False, tracking=True)
    decision_comment = fields.Text(
        string='Commentaire du responsable', readonly=True, copy=False)
    decision_user_id = fields.Many2one(
        'res.users', string='Décidé par', readonly=True, copy=False)
    decision_date = fields.Datetime(
        string='Date de décision', readonly=True, copy=False)
    final_reply = fields.Text(
        string='Réponse finale envoyée', readonly=True, copy=False)
    color = fields.Integer(compute='_compute_color')

    @api.depends('priority', 'state')
    def _compute_color(self):
        colors = {'urgent': 1, 'high': 2, 'normal': 4, 'low': 10}
        for ticket in self:
            ticket.color = colors.get(ticket.priority, 0)

    def _search_deadline_exceeded(self, operator, value):
        if operator not in ('=', '!=') or not isinstance(value, bool):
            raise UserError(_('Recherche non prise en charge.'))
        open_tickets = self.search([('state', 'not in', ('refused', 'resolved'))])
        exceeded = open_tickets.filtered('deadline_exceeded').ids
        if (operator == '=') == value:
            return [('id', 'in', exceeded)]
        return [('id', 'not in', exceeded)]

    @api.onchange('category_id')
    def _onchange_category_target(self):
        if self.category_id.target_delay:
            self.target_hours = self.category_id.target_delay

    @api.model_create_multi
    def create(self, vals_list):
        """Le délai cible du ticket est celui de sa catégorie (24 h, 48 h, 72 h...)."""
        for vals in vals_list:
            if vals.get('category_id') and 'target_hours' not in vals:
                category = self.env['smart.sav.category'].browse(vals['category_id'])
                if category.target_delay:
                    vals['target_hours'] = category.target_delay
        return super().create(vals_list)

    def write(self, vals):
        # L'analyse IA (route du lot 3) écrit la catégorie : le délai cible doit suivre.
        if vals.get('category_id') and 'target_hours' not in vals:
            category = self.env['smart.sav.category'].browse(vals['category_id'])
            if category.target_delay:
                vals = dict(vals, target_hours=category.target_delay)
        return super().write(vals)

    # ------------------------------------------------------------------ boutons
    def action_analyze(self):
        """Bouton « Analyser avec l'IA » : relance l'analyse dans n8n."""
        for ticket in self:
            if ticket.state not in ('new', 'analyzing', 'analysis_failed', 'to_validate'):
                raise UserError(_("Le ticket %s ne peut plus être analysé.", ticket.name))
        # La date d'analyse est effacée : sinon la route /result (lot 3) refuse le nouveau
        # résultat (« already_analyzed ») et le ticket reste bloqué en « En analyse ».
        self.write({'state': 'analyzing', 'ai_analysis_date': False})
        self.message_post(body=_("Analyse IA demandée par %s.", self.env.user.name))
        self._send_to_n8n('analysis_requested')
        return True

    def _open_decision_wizard(self, decision):
        self.ensure_one()
        if self.state != 'to_validate':
            raise UserError(_("Seul un ticket « À valider » peut recevoir une décision."))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Valider le ticket') if decision == 'accepted' else _('Refuser le ticket'),
            'res_model': 'smart.sav.decision.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_ticket_id': self.id,
                'default_decision': decision,
            },
        }

    def action_open_validate(self):
        return self._open_decision_wizard('accepted')

    def action_open_refuse(self):
        return self._open_decision_wizard('refused')

    def _apply_decision(self, decision, comment=False):
        """Enregistre la décision du responsable puis envoie l'événement « decision » à n8n."""
        self.ensure_one()
        self.write({
            'decision': decision,
            'decision_comment': comment or False,
            'decision_user_id': self.env.user.id,
            'decision_date': fields.Datetime.now(),
            'state': decision,
        })
        label = dict(self._fields['decision'].selection)[decision]
        body = Markup('<b>Décision du responsable : %s</b>') % label
        if comment:
            body += Markup('<br/>Commentaire : %s') % comment
        self.message_post(body=body)
        self._send_to_n8n('decision')

    def action_start(self):
        """Ticket accepté : le traitement commence (retour, échange ou réparation)."""
        self.filtered(lambda t: t.state == 'accepted').write({'state': 'in_progress'})
        return True

    def action_resolve(self):
        for ticket in self:
            if ticket.state not in ('accepted', 'in_progress'):
                raise UserError(_("Le ticket %s n'est pas en cours de traitement.", ticket.name))
        self.write({'state': 'resolved'})
        template = self.env.ref('smart_store_ai.mail_template_sav_cloture', raise_if_not_found=False)
        for ticket in self:
            ticket.message_post(body=_("Ticket résolu par %s.", self.env.user.name))
            if template and ticket.email:
                template.sudo().send_mail(ticket.id, force_send=True)
        return True
