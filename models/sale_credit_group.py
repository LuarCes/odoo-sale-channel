from odoo import api, fields, models

class SaleCreditGroup(models.Model):
    _name = "sale.credit.group"
    _description = "Grupo de crédito"

    name = fields.Char(string="Nombre", required=True)
    code = fields.Char(string="Código", required=True)
    channel_id = fields.Many2one(
        "sale.channel",
        string="Canal de venta",
        required=True,
    )

    company_id = fields.Many2one(
        "res.company",
        string="Compañía",
        required=True,
        default=lambda self: self.env.company,
    )

    currency_id = fields.Many2one(
        "res.currency",
        related="company_id.currency_id",
        string="Moneda",
    )

    global_credit = fields.Monetary(
        string="Crédito global",
        currency_field="currency_id",
        required=True,
    )

    partner_ids = fields.Many2many(
        "res.partner",
        "sale_credit_group_partner_rel",
        "group_id",
        "partner_id",
        string = "Clientes",
    )

    credit_used = fields.Monetary(
        string="Crédito utilizado",
        currency_field="currency_id",
        compute="_compute_credit",
    )

    credit_available = fields.Monetary(
        string="Crédito disponible",
        currency_field="currency_id",
        compute="_compute_credit",
    )

    _code_unique = models.Constraint(
        "UNIQUE(code)",
        "El código del grupo de crédito no puede repetirse.",
    )

    _global_credit_positive = models.Constraint(
        "CHECK(global_credit >=0)",
        "El crédito global no puede ser negativo.",
    )

    @api.depends("global_credit","partner_ids","channel_id","company_id")
    def _compute_credit(self):
        SaleOrder = self.env["sale.order"].sudo()
        AccountMove = self.env["account.move"].sudo()
        for group in self:
            used = 0.0
            partner_ids =group.partner_ids.ids
            if partner_ids and group.channel_id:
                orders = SaleOrder.search([
                    ("state","=","sale"),
                    ("channel_id","=", group.channel_id.id),
                    ("company_id","=",group.company_id.id),
                    ("partner_id.commercial_partner_id","in", partner_ids),
                ])
                used += sum(order._credit_uninvoiced_amount() for order in orders)

                invoices = AccountMove.search([
                    ("move_type","in", ("out_invoice","out_refund")),
                    ("state","=","posted"),
                    ("payment_state","in",("not_paid","partial")),
                    ("channel_id","=",group.channel_id.id),
                    ("company_id","=",group.company_id.id),
                    ("partner_id.commercial_partner_id","in", partner_ids),
                ])
                used += sum(invoices.mapped("amount_residual_signed"))
            group.credit_used = used 
            group.credit_available = group.global_credit - used 