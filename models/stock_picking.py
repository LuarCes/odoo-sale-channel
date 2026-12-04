from odoo import fields, models

class StockPicking(models.Model):
    _inherit = "stock.picking"

    channel_id = fields.Many2one(
        "sale.channel",
        string="Canal de venta",
        related="sale_id.channel_id",
        store=True,
        readonly=True,
    )