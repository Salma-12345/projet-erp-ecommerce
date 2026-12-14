"""Lot 4 : route d'écriture de la réponse finale (branche 2 « décision » de n8n)."""
import hmac

from markupsafe import Markup

from odoo import http
from odoo.http import request


class SavDecisionApi(http.Controller):

    @http.route("/smart/api/sav/<int:ticket_id>/final_reply", type="http",
                auth="public", methods=["POST"], csrf=False)
    def sav_final_reply(self, ticket_id, **kwargs):
        def reply(data, status=200):
            return request.make_json_response(data, status=status)

        # Même contrôle que la route du lot 3 : jeton Bearer, sudo() seulement après.
        token = request.env["ir.config_parameter"].sudo().get_param("smart_store.api_token")
        header = request.httprequest.headers.get("Authorization", "")
        if not token or not hmac.compare_digest(header.encode(), f"Bearer {token}".encode()):
            return reply({"error": "unauthorized"}, 401)

        try:
            data = request.get_json_data()
        except ValueError:
            return reply({"error": "invalid json"}, 400)
        if not isinstance(data, dict) or not data.get("reply"):
            return reply({"error": "field 'reply' is required"}, 400)

        env = request.env(su=True)
        ticket = env["smart.sav.ticket"].browse(ticket_id).exists()
        if not ticket:
            return reply({"error": "ticket not found"}, 404)
        if ticket.state not in ("accepted", "refused"):
            return reply({"error": "no decision on this ticket", "state": ticket.state}, 409)
        if ticket.final_reply:
            # Le workflow a déjà répondu : pas de doublon.
            return reply({"status": "already_sent", "state": ticket.state})

        ticket.final_reply = str(data["reply"])
        ticket.message_post(body=Markup(
            "<b>Réponse finale envoyée au client</b><br/>%s"
        ) % ticket.final_reply)
        return reply({"status": "ok", "state": ticket.state})
