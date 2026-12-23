import hmac

from markupsafe import Markup

from odoo import fields, http
from odoo.http import request


class SavApi(http.Controller):

    @http.route("/smart/api/sav/<int:ticket_id>/result", type="http",
                auth="public", methods=["POST"], csrf=False)
    def sav_result(self, ticket_id, **kwargs):
        def reply(data, status=200):
            return request.make_json_response(data, status=status)

        # sudo() seulement pour lire le jeton, puis après vérification
        token = request.env["ir.config_parameter"].sudo().get_param("smart_store.api_token")
        header = request.httprequest.headers.get("Authorization", "")
        if not token or not hmac.compare_digest(header.encode(), f"Bearer {token}".encode()):
            return reply({"error": "unauthorized"}, 401)

        try:
            data = request.get_json_data()
        except ValueError:
            return reply({"error": "invalid json"}, 400)
        if not isinstance(data, dict):
            return reply({"error": "invalid json"}, 400)

        env = request.env(su=True)
        ticket = env["smart.sav.ticket"].browse(ticket_id).exists()
        if not ticket:
            return reply({"error": "ticket not found"}, 404)
        if ticket.ai_analysis_date and not data.get("force"):
            return reply({"status": "already_analyzed", "state": ticket.state})

        vals = {"ai_analysis_date": fields.Datetime.now()}
        for key, field in (("summary", "ai_summary"),
                           ("photo_finding", "ai_photo_finding"),
                           ("draft_reply", "ai_draft_reply"),
                           ("decision_reason", "ai_decision_reason")):
            if data.get(key):
                vals[field] = str(data[key])
        for key in ("priority", "sentiment", "state"):
            if data.get(key):
                if data[key] not in ticket._fields[key].get_values(env):
                    return reply({"error": f"invalid {key}"}, 400)
                vals[key] = data[key]
        if data.get("category"):
            category = env["smart.sav.category"].search(
                [("name", "=", data["category"])], limit=1)
            if category:
                vals["category_id"] = category.id
        ticket.write(vals)

        ticket.message_post(body=Markup(
            "<b>Analyse IA</b><br/>Résumé : %s<br/>Motif : %s"
        ) % (vals.get("ai_summary", "-"), vals.get("ai_decision_reason", "-")))

        if vals.get("state") == "accepted":
            user_id = env["ir.config_parameter"].get_param("smart_store.stock_user_id")
            user = env["res.users"].browse(int(user_id or 0)).exists() or env.ref("base.user_admin")
            ticket.activity_schedule(
                "mail.mail_activity_data_todo", user_id=user.id,
                summary="Préparer le retour du produit")
        return reply({"status": "ok", "state": ticket.state})
