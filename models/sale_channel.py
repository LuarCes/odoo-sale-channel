from odoo import fields, models

class SaleChannel(models.Model):
    _name = "sale.channel"
    _description = "Canal de venta"

    name = fields.Char(string="Nombre", required=True)
    code = fields.Char(string="Código", required=True)
    warehouse_id = fields.Many2one("stock.warehouse", string="Depósito")
    journal_id = fields.Many2one(
        "account.journal",
        string="Diario de factura",
        domain="[('type', '=', 'sale')]",
    )

    _code_unique = models.Constraint(
        "UNIQUE(code)",
        "El código del canal no puede repetirse",
    )