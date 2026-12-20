import base64

from odoo import http
from odoo.exceptions import AccessError, MissingError
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal

TYPES_AUTORISES = ('return', 'exchange', 'repair', 'claim')

# Libellés montrés au client (les valeurs internes restent celles du modèle de Sarra)
ETATS_CLIENT = {
    'new': 'Reçue',
    'analyzing': "En cours d'analyse",
    'to_validate': "En cours d'examen",
    'accepted': 'Acceptée',
    'refused': 'Refusée',
    'in_progress': 'En traitement',
    'resolved': 'Résolue',
    'analysis_failed': "En cours d'examen",
}
TYPES_CLIENT = {
    'return': 'Retour',
    'exchange': 'Échange',
    'repair': 'Réparation',
    'claim': 'Réclamation',
}


class SavPortal(http.Controller):
    """Pièce 1 : le formulaire de demande SAV."""

    def _commandes_du_client(self):
        """Commandes confirmées du client connecté."""
        client = request.env.user.partner_id.commercial_partner_id
        return request.env['sale.order'].sudo().search([
            ('partner_id', 'child_of', client.id),
            ('state', '=', 'sale'),
        ])

    @http.route('/sav', type='http', auth='user', website=True)
    def sav_formulaire(self, **kw):
        """Affiche le formulaire de demande SAV."""
        lignes = self._commandes_du_client().order_line.filtered(
            lambda l: l.product_id and not l.display_type)
        return request.render('smart_store_ai.sav_formulaire', {
            'lignes': lignes,
        })

    @http.route('/sav/envoyer', type='http', auth='user',
                methods=['POST'], website=True)
    def sav_envoyer(self, ligne_id=None, ticket_type='return',
                    description='', **kw):
        """Reçoit le formulaire et crée le ticket."""
        ligne = request.env['sale.order.line'].sudo().browse(
            int(ligne_id or 0))
        # Sécurité : la ligne doit appartenir à une commande du client
        if not ligne.exists() or ligne.order_id not in self._commandes_du_client():
            return request.redirect('/sav')
        if ticket_type not in TYPES_AUTORISES:
            ticket_type = 'return'

        ticket = request.env['smart.sav.ticket'].sudo().create({
            'partner_id': request.env.user.partner_id.id,
            'sale_order_id': ligne.order_id.id,
            'product_id': ligne.product_id.id,
            'ticket_type': ticket_type,
            'description': description,
        })

        # Photos : rattachées au ticket comme pièces jointes
        for photo in request.httprequest.files.getlist('photos'):
            if photo.filename and (photo.mimetype or '').startswith('image/'):
                request.env['ir.attachment'].sudo().create({
                    'name': photo.filename,
                    'datas': base64.b64encode(photo.read()),
                    'res_model': 'smart.sav.ticket',
                    'res_id': ticket.id,
                    'mimetype': photo.mimetype,
                })

        # Pièce 4 : e-mail d'accusé de réception
        modele = request.env.ref('smart_store_ai.mail_template_sav_accuse')
        modele.sudo().send_mail(ticket.id)
        ticket.message_post(body="Accusé de réception envoyé au client par e-mail.")

        return request.render('smart_store_ai.sav_merci', {'ticket': ticket})


class SavCustomerPortal(CustomerPortal):
    """Pièce 2 : le suivi des demandes dans l'espace client (/my)."""

    def _prepare_home_portal_values(self, counters):
        """Ajoute le compteur de la carte « Mes demandes SAV » sur /my."""
        values = super()._prepare_home_portal_values(counters)
        if 'sav_count' in counters:
            values['sav_count'] = request.env['smart.sav.ticket'].search_count([])
        return values

    @http.route('/my/sav', type='http', auth='user', website=True)
    def portal_my_sav(self, **kw):
        """Liste des demandes du client connecté."""
        # PAS de sudo() ici : c'est la règle d'enregistrement qui filtre
        tickets = request.env['smart.sav.ticket'].search([])
        values = self._prepare_portal_layout_values()
        values.update({
            'tickets': tickets.sudo(),
            'etats': ETATS_CLIENT,
            'types': TYPES_CLIENT,
            'page_name': 'sav',
        })
        return request.render('smart_store_ai.portal_my_sav', values)

    @http.route('/my/sav/<int:ticket_id>', type='http', auth='user', website=True)
    def portal_my_sav_detail(self, ticket_id, **kw):
        """Détail d'une demande, seulement si elle appartient au client."""
        try:
            ticket = self._document_check_access('smart.sav.ticket', ticket_id)
        except (AccessError, MissingError):
            return request.redirect('/my/sav')
        photos = request.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'smart.sav.ticket'),
            ('res_id', '=', ticket.id),
        ])
        values = self._prepare_portal_layout_values()
        values.update({
            'ticket': ticket,
            'photos': photos,
            'etats': ETATS_CLIENT,
            'types': TYPES_CLIENT,
            'page_name': 'sav_detail',
        })
        return request.render('smart_store_ai.portal_my_sav_detail', values)