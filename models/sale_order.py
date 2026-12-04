from odoo import api, fields, models
from odoo.exceptions import UserError

class SaleOrder(models.Model):
    _inherit = "sale.order"

    channel_id = fields.Many2one(
        "sale.channel",
        string="Canal de venta",
        required=True,
    )

    credit_state = fields.Selection(
        [
            ("no_limit","Sin límite de crédito"),
            ("available","Crédito disponible"),
            ("blocked","Crédito bloqueado")
        ],
        string="Crédito",
        compute="_compute_credit_state",
        default="no_limit",
    )

    @api.onchange("channel_id")
    def _onchange_channel_id(self):
        if self.channel_id.warehouse_id:
            self.warehouse_id=self.channel_id.warehouse_id


    def _prepare_invoice(self):
        vals=super()._prepare_invoice()
        vals["channel_id"] = self.channel_id.id 
        if self.channel_id.journal_id:
            vals["journal_id"] = self.channel_id.journal_id.id 
        return vals 

    def _get_credit_group(self):
        self.ensure_one()
        partner =  self.partner_id.commercial_partner_id
        if not partner.credit_control or not self.channel_id:
            return self.env["sale.credit.group"]
        return partner.credit_group_ids.filtered(
            lambda g: g.channel_id == self.channel_id
        )[:1]

    def _credit_uninvoiced_amount(self):
        self.ensure_one()
        invoiced = sum(
            self.invoice_ids.filtered(
                lambda m: m.move_type == "out_invoice" and m.state == "posted"
            ).mapped("amount_total")
        )
        pending = max(self.amount_total - invoiced, 0.0)
        return self.currency_id._convert(
            pending,
            self.company_id.currency_id,
            self.company_id,
            fields.Date.context_today(self),
        )

    @api.depends("partner_id","channel_id","amount_total","state")
    def _compute_credit_state(self):
        for order in self:
            group = order._get_credit_group()
            if not group:
                order.credit_state = "no_limit"
            elif order.state not in ("draft","sent"):
                order.credit_state = "available"
            else:
                total = order.amount_total
                if order.currency_id:
                    total = order.currency_id._convert(
                        total,
                        group.currency_id,
                        group.company_id,
                        fields.Date.context_today(order),
                    )
                order.credit_state = (
                    "blocked" if total > group.credit_available else "available"
                )


    def action_confirm(self):
        self.invalidate_recordset(["credit_state"])
        blocked = self.filtered(lambda o: o.credit_state == "blocked")
        if blocked:
            raise UserError(
                    "No se puede confirmar %s: el importe supera el crédito "
                    "disponible del grupo de crédito del cliente."
                    % ", ".join(blocked.mapped("name")),
            )
        return super().action_confirm()